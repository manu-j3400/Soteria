"""
Compare a PyPI release with the one before it and report what the new code
does at install or import time that the old code didn't.

A blocklist only knows about malware after someone reports it. A hijacked
project (a compromised maintainer account, or a deleted name re-registered by
someone else) still has a history, though: the last legitimate release. This
script fetches both releases with fetch_pypi's extractor (archives are parsed,
never installed, built or imported), runs the v4 dataflow rules over each, and
reports two kinds of change:

  new findings      dataflow findings (download+exec, exfiltration, reverse
                    shell, ...) in the new release whose (file, rule, function)
                    did not fire in the old one
  new capabilities  install-time and import-time files (setup.py, build
                    hooks, a top-level package __init__.py) that gained
                    network, process, dynamic-code or encoded-payload
                    capabilities they did not have before

Exit status: 0 = nothing new at install/import time, 1 = review, 2 = could not
fetch or compare.

Usage:
  python3 -I release_diff.py requests                  # latest vs previous
  python3 -I release_diff.py somepkg --new 1.4.1 --old 1.4.0
  python3 -I release_diff.py --local OLD_DIR NEW_DIR   # already extracted
  python3 -I release_diff.py somepkg --json            # machine-readable
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dataflow_scan import scan  # noqa: E402
from features import is_install_time, iter_sources  # noqa: E402
from fetch_pypi import _http_get, fetch_release  # noqa: E402

# Module roots / call names that give code a capability worth noticing when it
# first appears in a file that runs on install or import.
NETWORK_MODULES = {"socket", "urllib", "urllib2", "urllib3", "http", "httplib", "requests",
                   "httpx", "aiohttp", "ftplib", "smtplib", "telnetlib", "paramiko",
                   "websocket", "websockets", "dns"}
PROCESS_MODULES = {"subprocess", "pty", "multiprocessing", "commands"}
PROCESS_CALLS = {"os.system", "os.popen", "os.execv", "os.execve", "os.execl", "os.execlp",
                 "os.spawnl", "os.spawnv", "os.startfile", "os.fork"}
DYNAMIC_CALLS = {"exec", "eval", "compile", "__import__", "importlib.import_module",
                 "marshal.loads", "pickle.loads", "types.FunctionType", "ctypes.CDLL",
                 "ctypes.cdll.LoadLibrary", "ctypes.windll.LoadLibrary"}
ENCODED_CALLS = {"base64.b64decode", "base64.b32decode", "base64.b85decode",
                 "base64.a85decode", "base64.decodebytes", "codecs.decode", "zlib.decompress",
                 "bytes.fromhex", "binascii.unhexlify", "binascii.a2b_base64"}
CAPABILITIES = ("network", "process", "dynamic_code", "encoded_payload")


@dataclass
class FileCaps:
    caps: set[str] = field(default_factory=set)
    evidence: dict[str, list[str]] = field(default_factory=dict)

    def add(self, cap: str, what: str) -> None:
        self.caps.add(cap)
        ev = self.evidence.setdefault(cap, [])
        if what not in ev and len(ev) < 5:
            ev.append(what)


def _dotted(node: ast.AST) -> str:
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if isinstance(node, ast.Name):
        parts.append(node.id)
    return ".".join(reversed(parts))


def capabilities(tree: ast.Module) -> FileCaps:
    """What a module can do, from its imports and calls. Parsed only."""
    fc = FileCaps()
    alias: dict[str, str] = {}  # local name -> dotted origin, for "from x import y"
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                root = a.name.split(".")[0]
                alias[a.asname or root] = a.name if a.asname else root
                if root in NETWORK_MODULES:
                    fc.add("network", f"import {a.name}")
                if root in PROCESS_MODULES:
                    fc.add("process", f"import {a.name}")
        elif isinstance(node, ast.ImportFrom) and node.module:
            root = node.module.split(".")[0]
            for a in node.names:
                alias[a.asname or a.name] = f"{node.module}.{a.name}"
            if root in NETWORK_MODULES:
                fc.add("network", f"from {node.module} import ...")
            if root in PROCESS_MODULES:
                fc.add("process", f"from {node.module} import ...")
        elif isinstance(node, ast.Call):
            name = _dotted(node.func)
            if not name:
                continue
            head, _, rest = name.partition(".")
            if head in alias:
                name = alias[head] + ("." + rest if rest else "")
            if name in PROCESS_CALLS:
                fc.add("process", f"{name}()")
            if name in DYNAMIC_CALLS or name.endswith(".__import__"):
                fc.add("dynamic_code", f"{name}()")
            if name in ENCODED_CALLS:
                fc.add("encoded_payload", f"{name}()")
    return fc


def _strip_root(rel: str) -> str:
    """Drop the '<dist>-<version>/' prefix of sdist paths so files line up
    across versions. Wheels have no such prefix."""
    first, _, rest = rel.partition("/")
    if rest and "-" in first and any(c.isdigit() for c in first.rpartition("-")[2]):
        return rest
    return rel


def _load(root: Path, rec: dict) -> tuple[dict[str, ast.Module], list[str]]:
    trees, unparsed = {}, []
    for rel, src in iter_sources(root, rec):
        key = _strip_root(rel)
        if src is None:
            unparsed.append(key)
            continue
        try:
            trees[key] = ast.parse(src)
        except (SyntaxError, ValueError, RecursionError, MemoryError):
            unparsed.append(key)
    return trees, unparsed


_TEST_PATH = re.compile(r"(^|/)(tests?|testing)/|(^|/)test_[^/]*\.py$|_test\.py$|conftest\.py$")
_PRERELEASE = re.compile(r"(a|b|c|rc|alpha|beta|pre|preview|dev)\.?\d*$|\.dev\d*", re.I)


def _runs_early(key: str) -> bool:
    """True for files that run on install or first import. Tests never do."""
    if _TEST_PATH.search(key):
        return False
    # is_install_time expects the sdist root prefix; give it a fake one.
    return is_install_time(f"pkg-0/{key}")


def is_prerelease(version: str) -> bool:
    return bool(_PRERELEASE.search(version))


def compare(old_root: Path, old_rec: dict, new_root: Path, new_rec: dict) -> dict:
    """Diff two extracted releases. Each rec needs name, version and path."""
    _, old_rows = scan(old_rec, str(old_root), rules="v4")
    _, new_rows = scan(new_rec, str(new_root), rules="v4")

    def sig(r):
        return (_strip_root(r["file"]), r["rule"], r["func"])

    old_sigs = {sig(r) for r in old_rows}
    new_findings = [
        {"file": _strip_root(r["file"]), "rule": r["rule"], "func": r["func"], "line": r["line"],
         "install_time": bool(r["install_time"])}
        for r in new_rows if sig(r) not in old_sigs
    ]

    old_trees, _ = _load(old_root, old_rec)
    new_trees, new_unparsed = _load(new_root, new_rec)
    new_caps = []
    for key, tree in sorted(new_trees.items()):
        if not _runs_early(key):
            continue
        before = capabilities(old_trees[key]).caps if key in old_trees else set()
        now = capabilities(tree)
        gained = [c for c in CAPABILITIES if c in now.caps and c not in before]
        if gained:
            new_caps.append({
                "file": key,
                "new_file": key not in old_trees,
                "gained": gained,
                "evidence": {c: now.evidence[c] for c in gained},
            })

    early_findings = [f for f in new_findings if f["install_time"]]
    review = bool(early_findings or new_caps)
    return {
        "name": new_rec["name"],
        "old": old_rec["version"],
        "new": new_rec["version"],
        "verdict": "review" if review else "no new install/import-time behavior",
        "new_findings": new_findings,
        "new_capabilities": new_caps,
        "added_files": sorted(set(new_trees) - set(old_trees)),
        "removed_files": sorted(set(old_trees) - set(new_trees)),
        "unparsed_new_files": new_unparsed,
    }


def previous_version(name: str, new: str | None) -> tuple[str, str]:
    """(old, new) by upload time, ignoring yanked releases and releases with no files."""
    proj = json.loads(_http_get(f"https://pypi.org/pypi/{name}/json"))
    uploaded = []
    for ver, files in proj.get("releases", {}).items():
        live = [f for f in files if not f.get("yanked")]
        if live:
            uploaded.append((min(f["upload_time_iso_8601"] for f in live), ver))
    uploaded.sort()
    versions = [v for _, v in uploaded]
    if new is None:
        new = proj["info"]["version"]
    if new not in versions:
        raise SystemExit(f"{name} {new}: no downloadable files on PyPI")
    earlier = versions[: versions.index(new)]
    if not is_prerelease(new):
        # Compare a final release with the last final release, not with a
        # prerelease from another line (httpx 1.0.dev* vs 0.x).
        earlier = [v for v in earlier if not is_prerelease(v)] or earlier
    if not earlier:
        raise SystemExit(f"{name} {new} is the first release; nothing to compare against")
    return earlier[-1], new


def format_text(d: dict) -> str:
    out = [f"{d['name']} {d['old']} -> {d['new']}: {d['verdict']}"]
    if d["new_capabilities"]:
        out.append("")
        out.append("New capabilities in code that runs on install or import:")
        for c in d["new_capabilities"]:
            tag = " (new file)" if c["new_file"] else ""
            out.append(f"  {c['file']}{tag}")
            for cap in c["gained"]:
                out.append(f"    + {cap}: {', '.join(c['evidence'][cap])}")
    if d["new_findings"]:
        out.append("")
        out.append("New dataflow findings:")
        for f in d["new_findings"]:
            when = "install/import time" if f["install_time"] else "runtime"
            out.append(f"  {f['rule']}  {f['file']}:{f['line']} in {f['func']} ({when})")
    if d["added_files"]:
        shown = ", ".join(d["added_files"][:8])
        more = f" (+{len(d['added_files']) - 8} more)" if len(d["added_files"]) > 8 else ""
        out.append("")
        out.append(f"Added .py files: {shown}{more}")
    if d["unparsed_new_files"]:
        out.append(f"Too big or unparseable in the new release: {', '.join(d['unparsed_new_files'][:5])}")
    return "\n".join(out)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("name", nargs="?", help="PyPI project name")
    p.add_argument("--new", help="new version (default: latest)")
    p.add_argument("--old", help="old version (default: the release before --new)")
    p.add_argument("--local", nargs=2, metavar=("OLD_DIR", "NEW_DIR"),
                   help="compare two already-extracted source trees instead of fetching")
    p.add_argument("--json", action="store_true", help="print JSON instead of text")
    a = p.parse_args(argv)

    if a.local:
        old_dir, new_dir = (Path(x).resolve() for x in a.local)
        d = compare(old_dir.parent, {"name": "local", "version": old_dir.name, "path": old_dir.name},
                    new_dir.parent, {"name": "local", "version": new_dir.name, "path": new_dir.name})
    else:
        if not a.name:
            p.error("give a project name or --local OLD_DIR NEW_DIR")
        try:
            old, new = (a.old, a.new) if a.old and a.new else previous_version(a.name, a.new)
        except Exception as e:  # network or PyPI error
            print(f"error: {e}", file=sys.stderr)
            return 2
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            recs = []
            for ver in (old, new):
                rec = fetch_release({"name": a.name, "version": ver}, root)
                if rec.get("status") != "ok":
                    print(f"error: {a.name} {ver}: {rec.get('status')}", file=sys.stderr)
                    return 2
                recs.append(rec)
            d = compare(root, recs[0], root, recs[1])

    print(json.dumps(d, indent=2) if a.json else format_text(d))
    return 1 if d["verdict"] == "review" else 0


if __name__ == "__main__":
    sys.exit(main())
