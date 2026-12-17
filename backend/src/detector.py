"""
Soteria detector: the v4 dataflow rules plus evasion handling.

Built from a read of the Datadog malware that v4 missed (see
backend/eval_pypi/RESULTS.md, "v5"). Everything is static: payloads are decoded
and parsed, never executed.

Additions over v4
  * Hidden payloads. String/bytes constants that are Python code, or decode to it
    (base64, urlsafe base64, hex, zlib/gzip/bz2/lzma, reversed strings, nested up
    to 3 levels), are parsed and analyzed as extra modules, so a downloader
    inside exec(b64decode("...")) is seen. Executing such a payload is itself
    reported as obfuscated_payload when it does more than pure computation.
  * Request-catcher hosts (webhook.site, interactsh/oast, pipedream, Burp
    Collaborator, canarytokens ...) in a module that makes network calls,
    including when the host is base64-encoded.
  * Install/import-time host fingerprinting: exfil_hostinfo in setup.py / build
    hooks / a top-level __init__.py, or in any module's top-level code (runs on
    import), becomes install_beacon. On the PyPI week: 2 of 15,203 releases in
    install files, 0 at module level.
  * v4 opt-ins: builtin_obfuscation, decoded_cmd_exec, shell commands built in
    variables, urlopen GET beacons.
"""
from __future__ import annotations

import ast
import base64
import copy
import binascii
import bz2
import gzip
import lzma
import re
import zlib
from pathlib import PurePosixPath

try:
    from dataflow_rules_v4 import _CRED_PATH, Finding, _only_reserved, analyze_package
except ImportError:  # pragma: no cover
    from backend.src.dataflow_rules_v4 import _CRED_PATH, Finding, _only_reserved, analyze_package

OPTS = frozenset({"urlopen_get", "obfuscation", "shell_consts", "cmd_position", "env_item", "hostid_auth",
                  "socket_vars", "stealer_sources", "session_dict"})

# Rules that only mark code suspicious. Everything else is strong.
WEAK_RULES = frozenset({"decoded_exec", "exfil_hostinfo", "exfil_env_via_param"})

INSTALL_TIME_NAMES = {"setup.py", "conftest.py", "hatch_build.py", "build.py", "_build.py",
                      "build_ext.py", "pdm_build.py", "__main__.py"}

COLLECTOR_HOSTS = re.compile(
    r"(webhook\.site|requestbin\.|pipedream\.net|\.oast\.(fun|pro|live|site|online|me)\b|oastify\.com|"
    r"\binteract\.sh\b|interactsh|burpcollaborator\.net|canarytokens\.(com|org)|dnslog\.cn|\bceye\.io|"
    r"\bbxss\.me|requestcatcher\.com|beeceptor\.com|hookbin\.com|oast-[a-z0-9-]+\.byted-dast\.com|"
    r"\.dnslog\.)", re.I)

_NET_HINT = re.compile(r"\b(requests|httpx|aiohttp|urllib3?|http\.client|urlopen|socket|"
                       r"getaddrinfo|gethostbyname|curl|wget|nslookup|Invoke-WebRequest)\b")
_B64ISH_ONE = re.compile(r"^[A-Za-z0-9+/_\-\s]+={0,2}$")


class _B64ISH:  # base64 text, possibly reversed (padding first)
    @staticmethod
    def match(t: str) -> bool:
        return bool(_B64ISH_ONE.match(t) or _B64ISH_ONE.match(t[::-1]))
_HEXISH = re.compile(r"^(?:[0-9a-fA-F]{2})+$")
_CODE_HINT = re.compile(r"\b(import|exec|eval|compile|urlopen|subprocess|os\.system|requests\.|"
                        r"socket|__import__|getattr|b64decode)\b")
_RISKY_NAMES = {"socket", "requests", "urllib", "http", "httpx", "subprocess", "ctypes", "winreg",
                "shutil", "sqlite3", "base64", "zlib", "marshal", "os", "sys", "platform", "getpass",
                "exec", "eval", "compile", "__import__", "getattr", "system", "popen", "Popen",
                "urlopen", "open", "check_output", "run", "startfile"}
_EXECS = {"exec", "eval", "compile"}
_CMD_CALLS = {"system", "popen", "Popen", "run", "call", "check_call", "check_output", "getoutput",
              "getstatusoutput", "startfile", "execv", "execve", "execl", "spawnv"}
_CMD_MODULES = {"os", "subprocess", "commands", "pty"}

MAX_DEPTH = 3
MAX_PAYLOADS = 40
MAX_DECODED = 2_000_000
MIN_LEN = 24


def _calls_setup(tree: ast.Module | None) -> bool:
    return tree is None or any(
        isinstance(n, ast.Call) and (getattr(n.func, "id", None) == "setup" or getattr(n.func, "attr", None) == "setup")
        for n in ast.walk(tree))


def _is_setup_script(tree: ast.Module) -> bool:
    imports = any(isinstance(n, (ast.Import, ast.ImportFrom)) and any(
        (getattr(n, "module", None) or a.name).split(".")[0] in {"setuptools", "distutils"} for a in n.names)
        for n in ast.walk(tree))
    return imports and _calls_setup(tree)


def is_install_time(rel: str, tree: ast.Module | None = None) -> bool:
    """setup.py and build hooks run at install; a top-level __init__.py runs at first import.
    A file named setup.py only counts when it actually calls setup() (CLI subcommands are
    often called setup.py too)."""
    parts = PurePosixPath(rel.split("::", 1)[0]).parts
    if not parts:
        return False
    if parts[-1] == "setup.py":
        return _calls_setup(tree)
    if tree is not None and _is_setup_script(tree):  # a setup script pasted under another name
        return True
    if parts[-1] in INSTALL_TIME_NAMES:
        return True
    return parts[-1] == "__init__.py" and (len(parts) <= 3 or (len(parts) == 4 and parts[1] == "src"))


# ── payload decoding ────────────────────────────────────────────────────────

def _decompress(b: bytes):
    for fn in (zlib.decompress, gzip.decompress, bz2.decompress, lzma.decompress,
               lambda x: zlib.decompress(x, -15)):
        try:
            out = fn(b)
            if out:
                yield out
        except Exception:
            continue


def _b64(s: str, min_len: int = MIN_LEN):
    t = re.sub(r"\s+", "", s)
    if len(t) < min_len or not _B64ISH.match(t):
        return
    for cand in (t, t[::-1]):
        if not _B64ISH_ONE.match(cand):
            continue
        pad = cand + "=" * (-len(cand) % 4)
        for dec in (base64.b64decode, base64.urlsafe_b64decode):
            try:
                out = dec(pad)
            except (binascii.Error, ValueError):
                continue
            if out:
                yield out


def _decodings(value: str | bytes, depth: int = 0, min_len: int = MIN_LEN):
    """Yield (text, hidden) pairs: plain or decoded text that a constant may carry."""
    if depth > MAX_DEPTH:
        return
    if isinstance(value, bytes):
        if len(value) > MAX_DECODED:
            return
        for d in _decompress(value):
            yield from _decodings(d, depth + 1)
        try:
            value = value.decode("utf-8")
        except UnicodeDecodeError:
            return
        if depth:
            yield value, True
        else:
            yield value, False
        if len(value) >= min_len and _B64ISH.match(value.strip()):
            for b in _b64(value, min_len):
                yield from _decodings(b, depth + 1)
        return
    if not isinstance(value, str) or len(value) > MAX_DECODED:
        return
    yield value, depth > 0
    st = value.strip()
    if len(st) >= min_len:
        if _B64ISH.match(st):
            for b in _b64(st, min_len):
                yield from _decodings(b, depth + 1)
        if len(st) >= 40 and _HEXISH.match(st):
            try:
                yield from _decodings(bytes.fromhex(st), depth + 1)
            except ValueError:
                pass
        if depth == 0 and _CODE_HINT.search(st[::-1]) and not _CODE_HINT.search(st):
            yield from _decodings(st[::-1], depth + 1)


def _as_code(text: str, hidden: bool) -> ast.Module | None:
    if len(text) < 12 or (not hidden and not _CODE_HINT.search(text)):
        return None
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return None
    calls = sum(isinstance(n, ast.Call) for n in ast.walk(tree))
    imports = any(isinstance(n, (ast.Import, ast.ImportFrom)) for n in ast.walk(tree))
    if calls == 0 or (not imports and len(tree.body) < 2 and calls < 2):
        return None
    return tree


def _risky(tree: ast.Module) -> bool:
    for n in ast.walk(tree):
        if isinstance(n, (ast.Import, ast.ImportFrom)):
            mods = [a.name for a in n.names] + ([n.module] if isinstance(n, ast.ImportFrom) and n.module else [])
            if any(m.split(".")[0] in _RISKY_NAMES for m in mods):
                return True
        if isinstance(n, ast.Call):
            f = n.func
            name = f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else ""
            if name in _RISKY_NAMES:
                return True
    return False


_DECODER_NAMES = {"b64decode", "urlsafe_b64decode", "b32decode", "b16decode", "b85decode", "a85decode",
                  "decodebytes", "unhexlify", "fromhex", "decompress"}


def _is_decoder_call(x: ast.Call) -> bool:
    f = x.func
    name = f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", "")
    if name in _DECODER_NAMES:
        return True
    # codecs.decode(s, "rot13" / "base64" / "hex") but not bytes.decode()
    return name == "decode" and isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) \
        and f.value.id == "codecs"


def _printable_cmd(text: str) -> bool:
    t = text.strip()
    return 2 <= len(t) <= 4000 and re.sub(r"[\r\n\t]", " ", t).isprintable() and any(ch.isalpha() for ch in t)


def _constants_any(tree: ast.AST):
    """String/bytes constants of any length (encoded commands can be short)."""
    for n in ast.walk(tree):
        if isinstance(n, ast.Constant) and isinstance(n.value, (str, bytes)) and len(n.value) >= 8:
            yield n


def _constants(tree: ast.AST):
    for n in ast.walk(tree):
        if isinstance(n, ast.Constant) and isinstance(n.value, (str, bytes)) and len(n.value) >= MIN_LEN:
            yield n


def _scope_of(tree: ast.Module) -> dict[int, str]:
    """id(node) -> name of the enclosing function ("<module>" at top level)."""
    out: dict[int, str] = {}

    def visit(node, scope):
        for child in ast.iter_child_nodes(node):
            s = child.name if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)) else scope
            out[id(child)] = s
            visit(child, s)
    visit(tree, "<module>")
    return out


def _payloads(rel: str, tree: ast.Module, budget: list[int], depth: int = 0):
    """Yield (rel, tree, line, hidden) for code carried in constants, recursively."""
    if depth >= MAX_DEPTH:
        return
    seen: set[int] = set()
    for const in _constants(tree):
        for text, hidden in _decodings(const.value):
            if budget[0] <= 0:
                return
            h = hash(text)
            if h in seen:
                continue
            seen.add(h)
            if not hidden and _only_reserved(text):
                # plain code in a string that only talks to example.invalid / *.test hosts is
                # test data (security tools ship fake attack scripts); it can reach no one
                continue
            sub = _as_code(text, hidden)
            if sub is None:
                continue
            budget[0] -= 1
            sub_rel = f"{rel}::payload@{const.lineno}"
            yield sub_rel, sub, const.lineno, hidden
            yield from _payloads(sub_rel, sub, budget, depth + 1)
            break


def _hidden_strings(tree: ast.Module):
    """(line, text) for every decoded (non-plain) string a module carries."""
    for const in _constants(tree):
        for text, hidden in _decodings(const.value):
            if hidden:
                yield const.lineno, text


# ── extra rules ─────────────────────────────────────────────────────────────

def _obfuscated_payload(rel: str, tree: ast.Module) -> list[Finding]:
    """exec/eval/compile of a constant that decodes to code doing more than arithmetic."""
    scope = _scope_of(tree)
    names: dict[str, list] = {}
    for n in ast.walk(tree):
        if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name):
            names.setdefault(n.targets[0].id, []).extend(_constants(n.value))
    out = []
    for n in ast.walk(tree):
        if not (isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in _EXECS and n.args):
            continue
        consts = list(_constants(n.args[0]))
        consts += [c for x in ast.walk(n.args[0]) if isinstance(x, ast.Name) for c in names.get(x.id, [])]
        for c in consts:
            if any(hidden and (sub := _as_code(t, True)) is not None and _risky(sub)
                   for t, hidden in _decodings(c.value)):
                out.append(Finding("obfuscated_payload", scope.get(id(n), "<module>"), n.lineno))
                break
    return out


def _decoded_inputs(expr: ast.AST, helpers: set[str], names: dict[str, list]) -> list:
    """Constants fed to a decoder (or a local helper) anywhere inside expr."""
    out = []
    for x in ast.walk(expr):
        if isinstance(x, ast.Call):  # b64decode(C), b64d(C), bytes.fromhex(C)
            fname = x.func.attr if isinstance(x.func, ast.Attribute) else getattr(x.func, "id", "")
            if _is_decoder_call(x) or (isinstance(x.func, ast.Name) and fname in helpers):
                out += [c for y in x.args for c in _constants_any(y)]
                out += [c for y in x.args for z in ast.walk(y) if isinstance(z, ast.Name)
                        for c in names.get(z.id, [])]
    return out


def _decoded_cmd(rel: str, tree: ast.Module) -> list[Finding]:
    """A shell command hidden in an encoded constant (base64/hex/zlib) and then run."""
    scope = _scope_of(tree)
    # local helpers count only when they wrap a real decoder: def b64d(s): return b64decode(s)
    helpers = {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
               and any(isinstance(c, ast.Call) and _is_decoder_call(c) for c in ast.walk(n))}
    names: dict[str, list] = {}
    decoded_vars: dict[str, list] = {}   # cmd = b64decode("...").decode()
    for n in ast.walk(tree):
        if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name):
            names.setdefault(n.targets[0].id, []).extend(_constants_any(n.value))
    for n in ast.walk(tree):
        if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name):
            decoded_vars.setdefault(n.targets[0].id, []).extend(_decoded_inputs(n.value, helpers, names))
    out = []
    for n in ast.walk(tree):
        if not isinstance(n, ast.Call):
            continue
        f = n.func
        cmd = (isinstance(f, ast.Attribute) and f.attr in _CMD_CALLS and isinstance(f.value, ast.Name)
               and f.value.id in _CMD_MODULES) or (isinstance(f, ast.Name) and f.id in _CMD_CALLS - {"run", "call"})
        if not cmd:
            continue
        consts = []
        for a in list(n.args) + [k.value for k in n.keywords]:
            consts += _decoded_inputs(a, helpers, names)
            consts += [c for x in ast.walk(a) if isinstance(x, ast.Name) for c in decoded_vars.get(x.id, [])]
        for c in consts:
            if any(hidden and _printable_cmd(t) for t, hidden in _decodings(c.value, min_len=8)):
                out.append(Finding("decoded_cmd_exec", scope.get(id(n), "<module>"), n.lineno))
                break
    return out


_NET_CALLS = {"get", "post", "put", "patch", "request", "urlopen", "Request", "urlretrieve",
              "create_connection", "connect", "gethostbyname", "getaddrinfo", "resolve", "query",
              "AsyncClient", "Client", "head", "delete"}


def _net_arg_names(tree: ast.Module) -> tuple[set[int], set[str]]:
    """ids of nodes inside network-call arguments, and names those arguments read
    (closed over assignments and for-loops, so `for u in urls: urlopen(u)` counts)."""
    deps: dict[str, set[str]] = {}
    for n in ast.walk(tree):
        if isinstance(n, ast.Assign):
            src = {x.id for x in ast.walk(n.value) if isinstance(x, ast.Name)}
            for t in n.targets:
                for x in ast.walk(t):
                    if isinstance(x, ast.Name):
                        deps.setdefault(x.id, set()).update(src)
        elif isinstance(n, (ast.For, ast.AsyncFor, ast.comprehension)):
            src = {x.id for x in ast.walk(n.iter) if isinstance(x, ast.Name)}
            for x in ast.walk(n.target):
                if isinstance(x, ast.Name):
                    deps.setdefault(x.id, set()).update(src)
    inside: set[int] = set()
    used: set[str] = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Call):
            name = n.func.attr if isinstance(n.func, ast.Attribute) else getattr(n.func, "id", "")
            if name in _NET_CALLS:
                for a in list(n.args) + [k.value for k in n.keywords]:
                    for x in ast.walk(a):
                        inside.add(id(x))
                        if isinstance(x, ast.Name):
                            used.add(x.id)
    todo = list(used)
    while todo:
        for d in deps.get(todo.pop(), ()):
            if d not in used:
                used.add(d)
                todo.append(d)
    return inside, used


def _collector(rel: str, tree: ast.Module, source_hint: str) -> list[Finding]:
    """A request-catcher host (possibly base64-encoded) that actually reaches a network call."""
    if not _NET_HINT.search(source_hint):
        return []

    def is_collector(text) -> bool:
        # a URL or host on its own, not a sentence or a command that mentions one
        return isinstance(text, str) and len(text) < 500 and not re.search(r"\s", text.strip()) \
            and bool(COLLECTOR_HOSTS.search(text))

    # a long literal list of service names is a blocklist, not a destination
    listed = {id(e) for n in ast.walk(tree) if isinstance(n, (ast.List, ast.Tuple, ast.Set)) and len(n.elts) >= 4
              for e in n.elts if isinstance(e, ast.Constant) and isinstance(e.value, str) and "://" not in e.value}
    hits = []
    for c in ast.walk(tree):
        if id(c) in listed:
            continue
        if isinstance(c, ast.Constant) and isinstance(c.value, (str, bytes)) and len(c.value) >= 8:
            if is_collector(c.value) or any(hidden and is_collector(t) for t, hidden in _decodings(c.value)):
                hits.append(c)
    if not hits:
        return []
    inside, used = _net_arg_names(tree)
    reaches = set(inside)
    for n in ast.walk(tree):
        if isinstance(n, ast.Assign) and any(isinstance(x, ast.Name) and x.id in used
                                             for t in n.targets for x in ast.walk(t)):
            reaches |= {id(x) for x in ast.walk(n.value)}
        elif isinstance(n, (ast.For, ast.AsyncFor)) and any(isinstance(x, ast.Name) and x.id in used
                                                             for x in ast.walk(n.target)):
            reaches |= {id(x) for x in ast.walk(n.iter)}
    scope = _scope_of(tree)
    for c in hits:
        if id(c) in reaches:
            return [Finding("collector_beacon", scope.get(id(c), "<module>"), c.lineno)]
    return []


# ── import aliases ──────────────────────────────────────────────────────────

class _Unalias(ast.NodeTransformer):
    """`from os import system as _s` / `import subprocess as sb`: rename uses back to the
    real names so the rules recognize them. Works on a copy; the caller's tree is untouched."""

    def __init__(self, names: dict[str, str]):
        self.names = names

    def visit_Name(self, node: ast.Name):
        real = self.names.get(node.id)
        if real is None:
            return node
        if "." in real:  # import urllib.request as rq  ->  urllib.request.<attr>
            parts = real.split(".")
            new: ast.expr = ast.Name(id=parts[0], ctx=ast.Load())
            for p in parts[1:]:
                new = ast.Attribute(value=new, attr=p, ctx=ast.Load())
            return ast.copy_location(new, node)
        return ast.copy_location(ast.Name(id=real, ctx=node.ctx), node)


def _unalias(tree: ast.Module) -> ast.Module:
    names: dict[str, str] = {}
    assigned: set[str] = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            for a in n.names:
                if a.asname and a.asname != a.name:
                    names[a.asname] = a.name
        elif isinstance(n, ast.ImportFrom):
            for a in n.names:
                if a.asname and a.asname != a.name and a.name != "*":
                    names[a.asname] = a.name
        elif isinstance(n, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
            for t in (n.targets if isinstance(n, ast.Assign) else [n.target]):
                assigned |= {x.id for x in ast.walk(t) if isinstance(x, ast.Name)}
    names = {k: v for k, v in names.items() if k not in assigned}  # rebound later: leave alone
    if not names:
        return tree
    out = _Unalias(names).visit(copy.deepcopy(tree))
    return ast.fix_missing_locations(out)


# ── encrypted payloads ──────────────────────────────────────────────────────

def _fernet_payloads(tree: ast.Module):
    """Fernet(KEY).decrypt(TOKEN) with both constants in the code: decrypt and yield the text."""
    try:
        from cryptography.fernet import Fernet
    except Exception:  # pragma: no cover
        return
    for n in ast.walk(tree):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "decrypt" \
                and n.args and isinstance(n.args[0], ast.Constant) and isinstance(n.func.value, ast.Call) \
                and n.func.value.args and isinstance(n.func.value.args[0], ast.Constant):
            key, token = n.func.value.args[0].value, n.args[0].value
            try:
                k = key.encode() if isinstance(key, str) else key
                t = token.encode() if isinstance(token, str) else token
                yield n.lineno, Fernet(k).decrypt(t)
            except Exception:
                continue


def _assign_values(tree: ast.Module) -> dict[str, list[ast.AST]]:
    vals: dict[str, list[ast.AST]] = {}
    for n in ast.walk(tree):
        if isinstance(n, ast.Assign):
            for t in n.targets:
                for x in ast.walk(t):
                    if isinstance(x, ast.Name):
                        vals.setdefault(x.id, []).append(n.value)
        elif isinstance(n, ast.NamedExpr):
            vals.setdefault(n.target.id, []).append(n.value)
    return vals


def _closure(expr: ast.AST, vals: dict[str, list[ast.AST]], limit: int = 400) -> list[ast.AST]:
    """expr plus every value assigned to the names it reads, transitively."""
    out, seen, todo = [expr], set(), [x.id for x in ast.walk(expr) if isinstance(x, ast.Name)]
    while todo and len(out) < limit:
        name = todo.pop()
        if name in seen:
            continue
        seen.add(name)
        for v in vals.get(name, []):
            out.append(v)
            todo += [x.id for x in ast.walk(v) if isinstance(x, ast.Name)]
    return out


def _is_decrypt_or_unmarshal(x: ast.AST) -> bool:
    if not isinstance(x, ast.Call):
        return False
    f = x.func
    if isinstance(f, ast.Attribute) and f.attr == "decrypt":
        return True
    return isinstance(f, ast.Attribute) and f.attr == "loads" and isinstance(f.value, ast.Name) \
        and f.value.id == "marshal"


def _scoped_values(tree: ast.Module) -> list[tuple[ast.AST, dict[str, list[ast.AST]]]]:
    """(scope node, name -> assigned values) for the module and each function; a function's
    view falls back to module-level assignments only for names it does not assign itself."""
    module_vals: dict[str, list[ast.AST]] = {}
    for st in tree.body:
        if not isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            for name, vs in _assign_values(ast.Module(body=[st], type_ignores=[])).items():
                module_vals.setdefault(name, []).extend(vs)
    out: list[tuple[ast.AST, dict[str, list[ast.AST]]]] = [(tree, module_vals)]
    for fn in ast.walk(tree):
        if isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
            own = _assign_values(ast.Module(body=fn.body, type_ignores=[]))
            out.append((fn, {**module_vals, **own}))
    return out


def _encrypted_exec(rel: str, tree: ast.Module) -> list[Finding]:
    """exec/eval/compile of something .decrypt()-ed or marshal.loads()-ed, directly or through
    a chain of variables in the same scope: an encrypted or compiled payload."""
    scope = _scope_of(tree)
    owner: dict[int, dict[str, list[ast.AST]]] = {}
    for node, vals in _scoped_values(tree):   # functions come after the module, so they win
        for x in ast.walk(node):
            owner[id(x)] = vals
    out = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in _EXECS and n.args:
            chain = _closure(n.args[0], owner.get(id(n), {}))
            nodes = [x for c in chain for x in ast.walk(c)]
            unpacks = any(_is_decrypt_or_unmarshal(x) or (isinstance(x, ast.Attribute) and x.attr == "loads"
                                                          and isinstance(x.value, ast.Name) and x.value.id == "marshal")
                          for x in nodes)
            # the blob must travel inside the code (a constant or a decoder over one); marshal of
            # bytes read from a file is ordinary import machinery (zipimport, pkgutil)
            carried = any((isinstance(x, ast.Constant) and isinstance(x.value, (str, bytes)) and len(x.value) >= MIN_LEN)
                          or (isinstance(x, ast.Call) and _is_decoder_call(x)) for x in nodes)
            if unpacks and carried:
                out.append(Finding("obfuscated_payload", scope.get(id(n), "<module>"), n.lineno))
    return out


_OBFUSCATOR_MARKERS = re.compile(r"pyobfuscate\.com|BlankOBF|Obfuscated with Hyperion|Kramer-Specter|"
                                 r"pyobfuscate=|# ?Obfuscated by|--obf--", re.I)


def _obfuscator(rel: str, tree: ast.Module, source_hint: str) -> list[Finding]:
    """Output of public obfuscators favored by PyPI malware (not PyArmor, which vendors use)
    that also executes something it rebuilt."""
    if not _OBFUSCATOR_MARKERS.search(source_hint):
        return []
    for n in ast.walk(tree):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in _EXECS:
            return [Finding("obfuscated_payload", "<module>", getattr(n, "lineno", 1))]
    return []


def _archive_exfil(rel: str, tree: ast.Module) -> list[Finding]:
    """Credential files written into an archive that is then sent over the network
    (wallet / browser-profile stealers zip the files and upload the zip)."""
    vals = _assign_values(tree)

    def credish(expr: ast.AST) -> bool:
        return any(isinstance(x, ast.Constant) and isinstance(x.value, str) and _CRED_PATH.search(x.value)
                   for c in _closure(expr, vals, 50) for x in ast.walk(c))

    archives: dict[str, ast.AST] = {}   # archive object name -> path expression
    for n in ast.walk(tree):
        items = []
        if isinstance(n, (ast.With, ast.AsyncWith)):
            items = [(it.optional_vars, it.context_expr) for it in n.items]
        elif isinstance(n, ast.Assign) and len(n.targets) == 1:
            items = [(n.targets[0], n.value)]
        for target, value in items:
            if isinstance(target, ast.Name) and isinstance(value, ast.Call) and value.args and \
                    (getattr(value.func, "id", None) in {"ZipFile", "TarFile"} or
                     getattr(value.func, "attr", None) in {"ZipFile", "TarFile"} or
                     (getattr(value.func, "attr", None) == "open" and
                      getattr(getattr(value.func, "value", None), "id", None) == "tarfile")):
                archives[target.id] = value.args[0]
    if not archives:
        return []
    stolen_paths = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in {"write", "add"} \
                and isinstance(n.func.value, ast.Name) and n.func.value.id in archives and n.args \
                and credish(n.args[0]):
            stolen_paths.append((archives[n.func.value.id], n))
    if not stolen_paths:
        return []
    inside, used = _net_arg_names(tree)
    scope = _scope_of(tree)
    for path, call in stolen_paths:
        names = {x.id for x in ast.walk(path) if isinstance(x, ast.Name)}
        # the archive path, or a file opened from it, reaches a network call
        opened = {t.id for n in ast.walk(tree) if isinstance(n, (ast.With, ast.AsyncWith))
                  for it in n.items if isinstance(it.optional_vars, ast.Name) and isinstance(it.context_expr, ast.Call)
                  and getattr(it.context_expr.func, "id", None) == "open" and it.context_expr.args
                  and {x.id for x in ast.walk(it.context_expr.args[0]) if isinstance(x, ast.Name)} & names
                  for t in [it.optional_vars]}
        if (names | opened) & used or any(id(x) in inside for x in ast.walk(path)):
            return [Finding("exfil_cred_file", scope.get(id(call), "<module>"), call.lineno)]
    return []


def analyze(modules: list[tuple[str, ast.Module]], snippet: bool = False) -> list[tuple[str, Finding]]:
    """modules: (rel_path, tree). snippet=True treats module-level code as import-time
    (a pasted file is assumed to be a module that runs on import)."""
    modules = [(rel, _unalias(tree)) for rel, tree in modules]
    budget = [MAX_PAYLOADS]
    extra = []
    for rel, tree in modules:
        extra.extend((r, t) for r, t, _line, _hidden in _payloads(rel, tree, budget))
        for line, blob in _fernet_payloads(tree):
            for text, _hidden in _decodings(blob):
                sub = _as_code(text, True)
                if sub is not None:
                    extra.append((f"{rel}::payload@{line}", _unalias(sub)))
                    break
    all_mods = list(modules) + extra

    found = list(analyze_package(all_mods, opts=OPTS))
    for rel, tree in all_mods:
        try:
            src_hint = ast.unparse(tree)
        except Exception:
            src_hint = ""
        found += [(rel, f) for f in _obfuscated_payload(rel, tree)]
        found += [(rel, f) for f in _decoded_cmd(rel, tree)]
        found += [(rel, f) for f in _encrypted_exec(rel, tree)]
        found += [(rel, f) for f in _obfuscator(rel, tree, src_hint)]
        found += [(rel, f) for f in _archive_exfil(rel, tree)]
        found += [(rel, f) for f in _collector(rel, tree, src_hint)]

    trees = dict(modules)
    install_rels = {rel for rel, tree in modules if is_install_time(rel, tree)}

    def installish(r: str) -> bool:
        base = r.split("::", 1)[0]
        return base in install_rels or (base not in trees and is_install_time(base))

    out = []
    for rel, f in found:
        # module-level code runs on import: 0 of 15,203 PyPI-week releases send host info there
        install = installish(rel) or bool(f.origin and installish(f.origin)) or f.func == "<module>"
        if f.rule == "exfil_hostinfo" and install:
            f = Finding("install_beacon", f.func, f.line, f.via, f.loose, f.origin)
        if f.rule == "exfil_env_bulk" and f.via:
            # "the whole environment" reached only through a function parameter is where the
            # taint is least precise (LLM / HTTP helpers that also receive env dicts)
            f = Finding("exfil_env_via_param", f.func, f.line, f.via, f.loose, f.origin)
        if "::payload@" in rel:
            # report on the line of the outer file that carries the payload
            outer, _, at = rel.partition("::payload@")
            f = Finding(f.rule, f.func, int(at.split("::")[0]), f.via or "hidden payload", f.loose, f.origin)
            rel = outer
        out.append((rel, f))
    return out
