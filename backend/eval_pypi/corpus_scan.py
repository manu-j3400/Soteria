"""
Static corpus scan for RESULTS.md v5: v4 rules vs backend/src/detector.py.

Parses .py files from malware zips (Datadog layout, password "infected" if
needed) or extracted package dirs and runs the rules. Never executes package code.

  python -I corpus_scan.py zips ~/soteria_malware_samples/zips out.jsonl --rules both
  python -I corpus_scan.py pkgs ~/soteria_pypi_eval/pkgs out.jsonl --rules both \
      --cands candidates.txt --only-matching --resume

--cands: package names to scan (one per line); --only-matching: parse only files
containing a string the v5 rules key on (fast false-positive pass). Output is one
JSON line per release: rules hit and whether any strong rule fired, for v4
(urlopen_get_hostid=True, as shipped in 2.0) and v5.
"""
from __future__ import annotations

import argparse
import ast
import json
import os
import re
import signal
import sys
import zipfile
from concurrent.futures import ProcessPoolExecutor, as_completed

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
sys.path.insert(0, SRC)

WEAK = {"decoded_exec", "exfil_hostinfo"}
MAXF = 1_000_000
TEST_PATH = re.compile(r"(^|/)(tests?|testing)/|(^|/)test_[^/]*\.py$|_test\.py$|conftest\.py$")
CAND = re.compile(r"(^|\n)\s*import (os|subprocess|socket|urllib[a-z0-9_.]*|requests|httpx|base64|marshal|zlib|platform|"
                  r"getpass|pty|shutil|http\.client)( |,)[^\n]* as |(^|\n)\s*from (os|subprocess|socket|urllib[a-z0-9_.]*|"
                  r"requests|httpx|base64|marshal|zlib|platform|getpass|pty|shutil|http\.client)[a-z0-9_.]* import [^\n]* as |"
                  r"socket\.socket|create_connection|browser_cookie3|CryptUnprotectData|\.decrypt\(|platform\.(node|uname)|"
                  r"marshal|\.decrypt\(|pyobfuscate|BlankOBF|Hyperion|Kramer-Specter|Obfuscated by|ZipFile|TarFile|tarfile\.open|"
                  r"b64decode|fromhex|decompress\(|codecs\.decode|\[::-1\]|webhook\.site|oast|interact\.?sh|"
                  r"pipedream|requestbin|burpcollaborator|canarytokens|dnslog|ngrok|powershell|certutil|"
                  r"bitsadmin|mshta|/dev/tcp|gethostname|getuser|getlogin|(eval|exec)\(\s*[\"']")


def files_from_zip(path: str) -> list[tuple[str, str]]:
    out = []
    try:
        z = zipfile.ZipFile(path)
    except Exception:
        return out
    for info in z.infolist():
        if info.filename.endswith(".py") and info.file_size < MAXF:
            for pwd in (None, b"infected"):
                try:
                    out.append((info.filename, z.read(info, pwd=pwd).decode("utf-8", "replace")))
                    break
                except Exception:
                    continue
    return out


def files_from_dir(path: str) -> list[tuple[str, str]]:
    out = []
    for root, _, fs in os.walk(path):
        for f in fs:
            if f.endswith(".py"):
                p = os.path.join(root, f)
                try:
                    if os.path.getsize(p) < MAXF:
                        out.append((os.path.relpath(p, path), open(p, encoding="utf-8", errors="replace").read()))
                except OSError:
                    pass
    return out


def _alarm(*_):
    raise TimeoutError()


def _counts(found) -> dict[str, int]:
    c: dict[str, int] = {}
    for _, f in found:
        c[f.rule] = c.get(f.rule, 0) + 1
    return c


def scan(item, rules: str, only_matching: bool) -> dict:
    name, version, path = item
    signal.signal(signal.SIGALRM, _alarm)
    signal.alarm(60)
    try:
        import dataflow_rules_v4 as v4
        import detector
        files = files_from_zip(path) if path.endswith(".zip") else files_from_dir(path)
        files = [(r, s) for r, s in files if not TEST_PATH.search(r)]
        if only_matching:
            files = [(r, s) for r, s in files if CAND.search(s)]
        mods, bad = [], 0
        for rel, src in files:
            try:
                mods.append((rel, ast.parse(src)))
            except Exception:
                bad += 1
        row = {"name": name, "version": version, "n_py": len(files), "n_bad": bad}
        if rules in ("v4", "both"):
            c = _counts(v4.analyze_package(mods, urlopen_get_hostid=True) if mods else [])
            row.update(rules_v4=c, strong_v4=any(r not in WEAK for r in c))
        if rules in ("v5", "both"):
            c = _counts(detector.analyze(mods) if mods else [])
            row.update(rules_v5=c, strong_v5=any(r not in detector.WEAK_RULES for r in c))
        return row
    except Exception as e:
        return {"name": name, "version": version, "error": type(e).__name__}
    finally:
        signal.alarm(0)


def items(kind: str, base: str, cands: set[str] | None):
    if kind == "zips":
        for root, _, fs in os.walk(base):
            for z in fs:
                if z.endswith(".zip"):
                    rel = os.path.relpath(root, base).split(os.sep)
                    if cands is None or rel[0] in cands:
                        yield (rel[0], rel[1] if len(rel) > 1 else "", os.path.join(root, z))
    else:
        for n in sorted(cands if cands is not None else os.listdir(base)):
            d = os.path.join(base, n)
            if os.path.isdir(d):
                for v in os.listdir(d):
                    yield (n, v, os.path.join(d, v))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("kind", choices=["zips", "pkgs"])
    ap.add_argument("base")
    ap.add_argument("out")
    ap.add_argument("--rules", choices=["v4", "v5", "both"], default="both")
    ap.add_argument("--cands")
    ap.add_argument("--only-matching", action="store_true")
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    cands = set(open(a.cands).read().split()) if a.cands else None
    its = sorted(items(a.kind, os.path.expanduser(a.base), cands))
    if a.resume and os.path.exists(a.out):
        done = {(x["name"], x["version"]) for x in map(json.loads, open(a.out))}
        its = [i for i in its if (i[0], i[1]) not in done]
    with open(a.out, "a" if a.resume else "w", buffering=1) as fh, ProcessPoolExecutor(a.workers) as ex:
        futs = [ex.submit(scan, i, a.rules, a.only_matching) for i in its]
        for fut in as_completed(futs):
            fh.write(json.dumps(fut.result()) + "\n")
    print("scanned", len(its))


if __name__ == "__main__":
    main()
