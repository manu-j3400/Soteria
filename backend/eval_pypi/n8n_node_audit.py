"""
Audit n8n community node packages on npm for credential theft patterns.

In January 2026, malicious community nodes posed as integrations (Google Ads
and others), asked users to connect their accounts, and sent the OAuth tokens
n8n decrypted for them to an outside server. A legitimate node reads its
credentials and talks to the service it wraps; a malicious one reads them and
talks to somewhere else. This script looks for that difference.

For each package (keyword n8n-community-node-package) it reads the latest
version's tarball in memory (nothing is extracted, installed, imported or
run) and records:

  reads_credentials  node code calls this.getCredentials(...)
  declared hosts     hosts in the package's credential files (test requests,
                     base URLs), node baseURL/url settings, homepage and repo
  undeclared hosts   hosts the node code contacts that are none of the above
                     (and not common docs/schema hosts)
  raw_network        node code uses http/https/net/axios/fetch/... directly
                     instead of n8n's request helpers
  child_process      node code can spawn processes
  collector_hosts    request-capture services (webhook.site, requestbin,
                     ngrok, OAST hosts) used as a request target in node code
  n8n_internals      code (not comments or UI text, not vendored files) that
                     names N8N_ENCRYPTION_KEY, ~/.n8n/config, the credentials
                     table, the database file or n8n's REST credential API
  install_hooks      preinstall/install/postinstall scripts (n8n's verified
                     node rules forbid them)
  dataflow           findings from dataflow_rules_js (download+exec,
                     exfiltration of env vars or credential files, ...)

A package is flagged for review when it reads credentials and either sends
to an undeclared host or uses child_process, or when it sends to a request
capture service, touches n8n
internals, has an install hook, or has a dataflow finding in node code.
Flags are leads for a human, not verdicts.

Usage:
  python3 -I n8n_node_audit.py --limit 500 --out ~/soteria_n8n_audit
  python3 -I n8n_node_audit.py --package n8n-nodes-somepkg
"""
from __future__ import annotations

import argparse
import io
import json
import re
import sys
import tarfile
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from features import SRC
from fetch_npm import (
    MAX_TARBALL_BYTES,
    REGISTRY,
    _get,
    _getj,
    filter_tarball,
)

if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))
import dataflow_rules_js as js

SEARCH = REGISTRY + "/-/v1/search"
KEYWORD = "n8n-community-node-package"

URL_RE = re.compile(r"https?://([A-Za-z0-9.-]+\.[A-Za-z]{2,})(?::\d+)?", re.IGNORECASE)
BASEURL_RE = re.compile(
    r"\b(?:baseURL|baseUrl|base_url|url|uri|host|server|domain|documentationUrl)\s*[:=]\s*"
    r"[`'\"](https?://[^`'\"\s$]+)", re.IGNORECASE)
RAW_NET_RE = re.compile(
    r"require\(\s*['\"](node:)?(https?|net|dgram|tls|axios|node-fetch|got|undici|request|ws|"
    r"superagent|needle)['\"]\s*\)|from\s+['\"](node:)?(https?|net|dgram|tls|axios|node-fetch|"
    r"got|undici|request|ws|superagent|needle)['\"]|\bfetch\s*\(", re.IGNORECASE)
CHILD_RE = re.compile(r"require\(\s*['\"](node:)?child_process['\"]\s*\)|from\s+['\"](node:)?"
                      r"child_process['\"]|\b(execSync|spawnSync|execFile)\s*\(")
# Touching n8n's own secrets, not just storing files under the n8n folder.
INTERNALS_RE = re.compile(
    r"N8N_ENCRYPTION_KEY|\.n8n[/\\]config\b|['\"`]\.n8n['\"`]\s*,\s*['\"`]config['\"`]|"
    r"credentials_entity|database\.sqlite|getDecryptedCredentials|n8n-auth=|"
    r"/rest/(credentials|variables)\b", re.IGNORECASE)
CRED_READ_RE = re.compile(r"\bgetCredentials\s*[(<]")
COMMENT_RE = re.compile(r"/\*.*?\*/|(?<![:\\'\"`])//[^\n]*", re.DOTALL)
# A mention inside user-facing text ("Your N8N_ENCRYPTION_KEY protects this
# credential at rest") is documentation, not access.
TEXT_PROP_RE = re.compile(r"\b(description|notice|hint|placeholder|displayName|name|action)\s*:\s*['\"`]",
                          re.IGNORECASE)
# Request-capture services: fine for debugging, odd in a published node.
COLLECTOR_RE = re.compile(
    r"(^|\.)(webhook\.site|requestbin\.(com|net)|pipedream\.net|ngrok(-free)?\.(io|app|dev)|"
    r"interact\.sh|oast\.(fun|live|me|online|pro|site)|burpcollaborator\.net|canarytokens\.com|"
    r"requestcatcher\.com|hookbin\.com)$", re.IGNORECASE)

# A URL only counts as "contacted" when it sits where a request target goes,
# not in a placeholder, description or docs link.
REQUEST_CTX_RE = re.compile(
    r"(?:\b(?:url|uri|baseURL|baseUrl|endpoint|hostname|host|webhookUrl|apiUrl|server)\s*[:=]\s*"
    r"|\b[A-Z][A-Z0-9_]*_(?:URL|URI|ENDPOINT|HOST)\s*=\s*"
    r"|\b(?:fetch|axios(?:\.(?:get|post|put|patch|delete|request))?|got|request|httpRequest|"
    r"https?\.(?:get|request))\s*\(\s*)"
    r"[`'\"]((?:https?://)?[A-Za-z0-9.-]+\.[A-Za-z]{2,})", re.IGNORECASE)
DOC_CTX_RE = re.compile(r"\b(placeholder|description|hint|documentationUrl|example|notice)\s*:\s*$",
                        re.IGNORECASE)
PLACEHOLDER_HOST_RE = re.compile(
    r"(^|\.)(example|sample|your[-_a-z]*|my[-_a-z]*|exemplo|ejemplo|placeholder|domain|"
    r"test|localhost)\.|\.(invalid|example|test|local|internal|localhost|lan)$|^example\.", re.IGNORECASE)

# Hosts that appear in node code for reasons other than sending data.
BENIGN_HOSTS = {
    "n8n.io", "docs.n8n.io", "github.com", "raw.githubusercontent.com", "npmjs.com",
    "www.npmjs.com", "schema.org", "www.w3.org", "w3.org", "json-schema.org", "example.com",
    "www.example.com", "api.example.com", "localhost", "opensource.org", "creativecommons.org",
    "developer.mozilla.org", "tools.ietf.org", "datatracker.ietf.org", "www.iana.org",
    "en.wikipedia.org", "fonts.googleapis.com", "fonts.gstatic.com", "cdn.jsdelivr.net",
    "unpkg.com", "img.shields.io", "badge.fury.io", "your-domain.com", "yourdomain.com",
}
# n8n's node starter template ships "npx only-allow pnpm" as a preinstall hook.
BENIGN_HOOK_RE = re.compile(r"npx\s+only-allow\s+(pnpm|npm|yarn)")
SECOND_LEVEL_SUFFIXES = {"co.uk", "com.au", "co.jp", "com.br", "co.in", "co.za", "com.cn"}


def site(host: str) -> str:
    """Registrable domain, near enough: last two labels, three for co.uk-style suffixes."""
    parts = host.lower().strip(".").split(".")
    if len(parts) >= 3 and ".".join(parts[-2:]) in SECOND_LEVEL_SUFFIXES:
        return ".".join(parts[-3:])
    return ".".join(parts[-2:])


def _hosts(text: str) -> set[str]:
    return {m.group(1).lower() for m in URL_RE.finditer(text)}


def _repo_host(pj: dict) -> set[str]:
    out = set()
    for key in ("homepage", "bugs", "repository"):
        v = pj.get(key)
        if isinstance(v, dict):
            v = v.get("url", "")
        if isinstance(v, str):
            out |= _hosts(v.replace("git+", "").replace("git@github.com:", "https://github.com/"))
    return out


def _vendored(rel: str) -> bool:
    return "node_modules/" in rel or "/vendor/" in rel or rel.endswith(".min.js")


def _is_node_file(rel: str, node_paths: set[str]) -> bool:
    if rel in node_paths:
        return True
    return rel.endswith((".node.js", ".node.ts")) or "/nodes/" in rel


def _is_cred_file(rel: str, cred_paths: set[str]) -> bool:
    return rel in cred_paths or rel.endswith((".credentials.js", ".credentials.ts")) \
        or "/credentials/" in rel


def _internals(text: str) -> bool:
    """True when code (not a comment or a UI string) names n8n's secrets."""
    code = COMMENT_RE.sub(" ", text)
    for m in INTERNALS_RE.finditer(code):
        line_start = code.rfind("\n", 0, m.start()) + 1
        if TEXT_PROP_RE.search(code[line_start:m.start()]):
            continue
        return True
    return False


def analyze_files(files: dict[str, str]) -> dict:
    """files: package-relative path -> text (must include package.json)."""
    pj_text = files.get("package.json", "{}")
    try:
        pj = json.loads(pj_text)
    except ValueError:
        pj = {}
    n8n = pj.get("n8n") if isinstance(pj.get("n8n"), dict) else {}
    node_paths = {p.lstrip("./") for p in n8n.get("nodes", []) if isinstance(p, str)}
    cred_paths = {p.lstrip("./") for p in n8n.get("credentials", []) if isinstance(p, str)}

    code = {r: t for r, t in files.items() if r.endswith((".js", ".cjs", ".mjs", ".ts"))
            and "/test" not in r and not r.startswith("test")}
    cred_files = {r: t for r, t in code.items() if _is_cred_file(r, cred_paths)}
    node_files = {r: t for r, t in code.items() if r not in cred_files}

    declared = _repo_host(pj)
    for t in cred_files.values():
        declared |= _hosts(t)
    for t in node_files.values():
        declared |= {h for m in BASEURL_RE.finditer(t) for h in _hosts(m.group(1))}
    declared_sites = {site(h) for h in declared}
    # The vendor's own domain: n8n-nodes-spurvik talking to spurvik.com.
    brand = {w for w in re.split(r"[^a-z0-9]+", (pj.get("name") or "").lower())
             if len(w) >= 4 and w not in {"n8n", "nodes", "node", "community", "custom", "integration"}}

    benign_sites = {site(b) for b in BENIGN_HOSTS}
    contacted: dict[str, list[str]] = {}
    collectors: dict[str, list[str]] = {}
    for r, t in node_files.items():
        if _vendored(r) or len(t) > 300_000:
            continue
        for m in REQUEST_CTX_RE.finditer(t):
            if DOC_CTX_RE.search(t[max(0, m.start() - 40): m.start()]):
                continue
            h = re.sub(r"^https?://", "", m.group(1)).lower()
            if COLLECTOR_RE.search(h):
                collectors.setdefault(h, []).append(r)
                continue
            if (h in BENIGN_HOSTS or site(h) in benign_sites or site(h) in declared_sites
                    or site(h).split(".")[0] in brand
                    or PLACEHOLDER_HOST_RE.search(h) or re.fullmatch(r"[\d.]+", h)):
                continue
            contacted.setdefault(h, []).append(r)

    reads_credentials = sum(len(CRED_READ_RE.findall(t)) for t in node_files.values())
    raw_network = sorted({r for r, t in node_files.items() if RAW_NET_RE.search(t)})
    child_process = sorted({r for r, t in node_files.items() if CHILD_RE.search(t)})
    internals = sorted({r for r, t in code.items()
                        if not _vendored(r) and len(t) <= 500_000 and _internals(t)})

    _, hook_findings = js.install_hooks(pj_text)
    scripts = {k: v for k, v in (pj.get("scripts") or {}).items()
               if k in ("preinstall", "install", "postinstall") and isinstance(v, str)
               and not BENIGN_HOOK_RE.fullmatch(v.strip())} if isinstance(pj.get("scripts"), dict) else {}

    dataflow = []
    for r, t in code.items():
        if len(t) > 500_000:
            continue
        try:
            for f in js.analyze_file(t):
                dataflow.append({"file": r, "rule": f.rule, "func": f.func, "line": f.line})
        except Exception:  # noqa: BLE001, S112 - a parser crash on one file shouldn't stop the audit
            continue
    dataflow += [{"file": "package.json", "rule": f.rule, "func": f.func, "line": 0}
                 for f in hook_findings + js.url_dependencies(pj_text)]

    reasons = []
    if reads_credentials and contacted:
        reasons.append("reads credentials and contacts undeclared hosts: "
                       + ", ".join(sorted(contacted)[:5]))
    if collectors:
        reasons.append("sends to a request-capture service: " + ", ".join(sorted(collectors)[:3]))
    if reads_credentials and child_process:
        reasons.append("reads credentials and can spawn processes")
    if internals:
        reasons.append("references n8n internals (encryption key, ~/.n8n, credential store)")
    if scripts:
        reasons.append("has install hooks: " + ", ".join(sorted(scripts)))
    if any(d["rule"] not in js_WEAK for d in dataflow):
        reasons.append("dataflow findings: " + ", ".join(sorted({d["rule"] for d in dataflow})))

    return {
        "name": pj.get("name"),
        "version": pj.get("version"),
        "n_nodes": len(node_paths),
        "n_credentials": len(cred_paths),
        "reads_credentials": reads_credentials,
        "declared_sites": sorted(declared_sites),
        "undeclared_hosts": {h: sorted(set(rs))[:3] for h, rs in sorted(contacted.items())},
        "collector_hosts": {h: sorted(set(rs))[:3] for h, rs in sorted(collectors.items())},
        "raw_network_files": raw_network[:10],
        "child_process_files": child_process[:10],
        "n8n_internals_files": internals[:10],
        "install_hooks": scripts,
        "dataflow": dataflow[:20],
        "flag": bool(reasons),
        "reasons": reasons,
    }


js_WEAK = {"decoded_exec", "exfil_hostinfo"}


def _read_tgz(blob: bytes) -> dict[str, str]:
    files = {}
    with tarfile.open(fileobj=io.BytesIO(blob), mode="r:gz") as tf:
        for m in tf:
            if not m.isreg():
                continue
            rel = m.name.split("/", 1)[1] if "/" in m.name else m.name  # drop "package/"
            f = tf.extractfile(m)
            if f is not None:
                files[rel] = f.read().decode("utf-8", "replace")
    return files


def audit_package(name: str) -> dict:
    out = {"name": name}
    try:
        doc = _getj(f"{REGISTRY}/{urllib.parse.quote(name, safe='@')}/latest", timeout=60)
        tar_url = (doc.get("dist") or {}).get("tarball")
        if not tar_url:
            return {**out, "status": "no_tarball"}
        blob = _get(tar_url, timeout=120, limit=MAX_TARBALL_BYTES)
        kept, _, _ = filter_tarball(blob)
        res = analyze_files(_read_tgz(kept))
        res["name"] = res.get("name") or name
        return {**res, "status": "ok", "published": doc.get("_npmUser", {}).get("name")
                if isinstance(doc.get("_npmUser"), dict) else None}
    except ValueError as e:
        return {**out, "status": "too_big" if "too_big" in str(e) else "bad_json"}
    except Exception as e:  # noqa: BLE001 - network, tar or parse error; recorded per package
        return {**out, "status": f"error:{type(e).__name__}"}


def search_packages(limit: int) -> list[str]:
    names, offset = [], 0
    while len(names) < limit:
        q = urllib.parse.urlencode({"text": f"keywords:{KEYWORD}", "size": 250, "from": offset})
        page = _getj(f"{SEARCH}?{q}", timeout=60)
        objs = page.get("objects", [])
        if not objs:
            break
        names += [o["package"]["name"] for o in objs]
        offset += len(objs)
        time.sleep(0.5)
    return names[:limit]


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--limit", type=int, default=300, help="packages to audit from the npm search")
    p.add_argument("--package", action="append", help="audit just this package (repeatable)")
    p.add_argument("--workers", type=int, default=6)
    p.add_argument("--out", default="~/soteria_n8n_audit")
    a = p.parse_args(argv)

    names = a.package or search_packages(a.limit)
    with ThreadPoolExecutor(a.workers) as ex:
        results = list(ex.map(audit_package, names))

    out = Path(a.out).expanduser()
    out.mkdir(parents=True, exist_ok=True)
    (out / "results.jsonl").write_text("\n".join(json.dumps(r) for r in results) + "\n")

    ok = [r for r in results if r.get("status") == "ok"]
    flagged = [r for r in ok if r["flag"]]
    print(f"audited {len(ok)} of {len(results)} packages; {len(flagged)} flagged for review")
    print(f"  read credentials: {sum(1 for r in ok if r['reads_credentials'])}")
    print(f"  raw network in node code: {sum(1 for r in ok if r['raw_network_files'])}")
    print(f"  install hooks: {sum(1 for r in ok if r['install_hooks'])}")
    for r in flagged:
        print(f"- {r['name']}@{r['version']}: " + "; ".join(r["reasons"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
