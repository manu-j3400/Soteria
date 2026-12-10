"""
Ask an LLM whether each release is malicious, on the same dataset the rules
and models are scored on, so precision.py can compare them side by side.

Built for Cisco's Foundation-Sec-8B-Instruct, but any model behind an
OpenAI-compatible /v1/chat/completions endpoint works (vLLM, llama.cpp
server, SGLang, a hosted API). Parses only; nothing is imported or executed.

Each release becomes one prompt: install-time files first (setup.py, build
hooks, top-level __init__.py, which run on install or first import), then the
remaining non-test files smallest first, cut to --max-chars. The model answers
in JSON with a verdict, a confidence and a one-line reason.

Writes <data>/scores/llm/:
  packages.csv    name, version, llm_flag, llm_conf, prompt/completion tokens,
                  latency, truncated, error
  reasons.jsonl   the model's reason per release
  run.json        model, endpoint, prompt version, totals and cost per release

The run resumes: releases already in packages.csv are skipped, so a long run
can be stopped and restarted. Delete the directory (or pass --out) to start over.

Serving the model (needs a GPU with ~20 GB, e.g. an A10G or L4, for bf16):
  vllm serve fdtn-ai/Foundation-Sec-8B-Instruct --max-model-len 16384

Usage:
  python3 -I llm_scan.py --data ~/soteria_pypi_eval --endpoint http://localhost:8000
  python3 -I llm_scan.py --data ~/soteria_malware_samples --endpoint http://localhost:8000
  python3 -I precision.py --data ~/soteria_pypi_eval --tag baseline   # adds llm rows

Then precision.py reports the llm, llm_and_df and llm_or_df rules next to the
existing ones.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from features import is_install_time, iter_sources, read_jsonl  # noqa: E402

DEFAULT_MODEL = "fdtn-ai/Foundation-Sec-8B-Instruct"
PROMPT_VERSION = "v1"
_TEST_PATH = re.compile(r"(^|/)(tests?|testing)/|(^|/)test_[^/]*\.py$|_test\.py$|conftest\.py$")

SYSTEM_PROMPT = (
    "You are a malware analyst reviewing a Python package release from PyPI. "
    "Decide whether it is malicious: it steals credentials, tokens or environment "
    "data, downloads and runs remote code, opens a backdoor or reverse shell, or "
    "hides a payload behind encoding. Ordinary SDKs that read their own API key, "
    "bots, installers, telemetry the package documents, and security tools are "
    "benign unless they also do one of those things covertly. "
    'Answer with JSON only: {"verdict": "malicious" or "benign", '
    '"confidence": a number from 0 to 1, "reason": one short sentence}.'
)

CSV_FIELDS = ["name", "version", "llm_flag", "llm_conf", "prompt_tokens", "completion_tokens",
              "latency_s", "truncated", "chars", "error"]


def build_context(rec: dict, root: Path, max_chars: int) -> tuple[str, bool, int]:
    """Return (prompt body, truncated, number of files included).

    Install-time files go first because that is where droppers live; the rest
    follow smallest first so the budget covers as many files as possible.
    Oversized files are named but not included.
    """
    install, other, skipped = [], [], []
    for rel, src in iter_sources(root, rec):
        if _TEST_PATH.search(rel):
            continue
        if src is None:
            skipped.append(rel)
            continue
        (install if is_install_time(rel) else other).append((rel, src))
    other.sort(key=lambda x: len(x[1]))
    header = f"Package: {rec['name']} {rec['version']}\n"
    if skipped:
        header += "Files over 1 MB, not shown: " + ", ".join(skipped[:20]) + "\n"
    parts, used, truncated, n = [header], len(header), False, 0
    for rel, src in install + other:
        block = f"\n### {rel}\n{src}\n"
        if used + len(block) > max_chars:
            room = max_chars - used
            if room > 500:  # a useful slice, not a lone header
                parts.append(block[:room] + "\n[... cut ...]\n")
                n += 1
            truncated = True
            break
        parts.append(block)
        used += len(block)
        n += 1
    return "".join(parts), truncated, n


_JSON_OBJ = re.compile(r"\{.*\}", re.DOTALL)


def parse_verdict(text: str) -> tuple[int, float, str]:
    """Return (flag, confidence, reason). Falls back to keyword matching when
    the model wraps or breaks the JSON; an unreadable answer is not a flag."""
    m = _JSON_OBJ.search(text or "")
    if m:
        try:
            obj = json.loads(m.group(0))
            verdict = str(obj.get("verdict", "")).strip().lower()
            try:
                conf = float(obj.get("confidence", 0.0))
            except (TypeError, ValueError):
                conf = 0.0
            conf = min(max(conf, 0.0), 1.0)
            return int(verdict == "malicious"), conf, str(obj.get("reason", ""))[:300]
        except (json.JSONDecodeError, AttributeError):
            pass
    low = (text or "").lower()
    if re.search(r"\bverdict\W+malicious\b", low) or re.match(r"\s*malicious\b", low):
        return 1, 0.5, (text or "")[:300]
    return 0, 0.0, (text or "")[:300]


def ask(endpoint: str, model: str, body: str, api_key: str | None, timeout: float,
        max_tokens: int, retries: int = 3) -> dict:
    url = endpoint.rstrip("/")
    if not url.endswith("/chat/completions"):
        url += "/v1/chat/completions" if not url.endswith("/v1") else "/chat/completions"
    payload = json.dumps({
        "model": model,
        "messages": [{"role": "system", "content": SYSTEM_PROMPT},
                     {"role": "user", "content": body}],
        "temperature": 0,
        "max_tokens": max_tokens,
    }).encode()
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    last: Exception | None = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, data=payload, headers=headers)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            last = e
            if e.code < 500 and e.code != 429:
                break  # a bad request will not fix itself
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
            last = e
        time.sleep(2 ** attempt)
    raise RuntimeError(f"request failed: {last!r}"[:200])


def scan_one(rec: dict, root: Path, a) -> tuple[dict, dict]:
    body, truncated, _ = build_context(rec, root, a.max_chars)
    t0 = time.time()
    row = {"name": rec["name"], "version": rec["version"], "truncated": int(truncated),
           "chars": len(body), "llm_flag": 0, "llm_conf": 0.0, "prompt_tokens": 0,
           "completion_tokens": 0, "latency_s": 0.0, "error": ""}
    try:
        resp = ask(a.endpoint, a.model, body, a.api_key, a.timeout, a.max_tokens)
        text = resp["choices"][0]["message"]["content"]
        flag, conf, reason = parse_verdict(text)
        usage = resp.get("usage") or {}
        row.update(llm_flag=flag, llm_conf=conf, prompt_tokens=usage.get("prompt_tokens", 0),
                   completion_tokens=usage.get("completion_tokens", 0))
    except Exception as e:  # recorded per row; the run goes on
        reason, row["error"] = "", repr(e)[:200]
    row["latency_s"] = round(time.time() - t0, 3)
    return row, {"name": rec["name"], "version": rec["version"], "reason": reason}


def load_records(root: Path) -> list[dict]:
    recs = [r for r in read_jsonl(root / "manifest.jsonl") if r.get("status") == "ok"]
    for r in recs:
        if "zip" in r:  # Datadog sample layout, same as dataflow_scan.py
            r.update(name=r["pkg"], version=r["path"].split("/")[1])
    return list({(r["name"], r["version"]): r for r in recs}.values())


def done_keys(path: Path) -> set[tuple[str, str]]:
    if not path.exists():
        return set()
    with open(path, newline="") as fh:
        return {(r["name"], r["version"]) for r in csv.DictReader(fh) if not r.get("error")}


def main(argv: list[str] | None = None) -> dict:
    p = argparse.ArgumentParser()
    p.add_argument("--data", default="~/soteria_pypi_eval")
    p.add_argument("--endpoint", required=True, help="base URL of an OpenAI-compatible server")
    p.add_argument("--model", default=DEFAULT_MODEL)
    p.add_argument("--api-key", default=None)
    p.add_argument("--out", default="llm", help="subdirectory of <data>/scores")
    p.add_argument("--max-chars", type=int, default=24000,
                   help="prompt budget per release (~4 chars per token)")
    p.add_argument("--max-tokens", type=int, default=200)
    p.add_argument("--workers", type=int, default=8, help="concurrent requests")
    p.add_argument("--timeout", type=float, default=120)
    p.add_argument("--limit", type=int, default=0, help="scan at most N releases (0 = all)")
    p.add_argument("--only", default=None, help="CSV with name,version columns to restrict the run")
    p.add_argument("--gpu-usd-per-hour", type=float, default=0.0,
                   help="price of the serving GPU, to report cost per release")
    a = p.parse_args(argv)

    root = Path(a.data).expanduser()
    recs = load_records(root)
    if a.only:
        with open(a.only, newline="") as fh:
            keep = {(r["name"], r["version"]) for r in csv.DictReader(fh)}
        recs = [r for r in recs if (r["name"], r["version"]) in keep]
    out_dir = root / "scores" / a.out
    out_dir.mkdir(parents=True, exist_ok=True)
    pk_path = out_dir / "packages.csv"
    done = done_keys(pk_path)
    todo = [r for r in recs if (r["name"], r["version"]) not in done]
    if a.limit:
        todo = todo[:a.limit]

    # rows that errored last time are retried; drop their old lines
    if pk_path.exists():
        with open(pk_path, newline="") as fh:
            keep_rows = [r for r in csv.DictReader(fh) if (r["name"], r["version"]) in done]
    else:
        keep_rows = []
    with open(pk_path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=CSV_FIELDS)
        w.writeheader()
        w.writerows(keep_rows)

    t0, n_err, tok_in, tok_out, n_flag = time.time(), 0, 0, 0, 0
    with open(pk_path, "a", newline="") as fh, open(out_dir / "reasons.jsonl", "a") as rh, \
            ThreadPoolExecutor(a.workers) as ex:
        w = csv.DictWriter(fh, fieldnames=CSV_FIELDS)
        futs = [ex.submit(scan_one, r, root, a) for r in todo]
        for i, fut in enumerate(as_completed(futs), 1):
            row, reason = fut.result()
            w.writerow(row)
            fh.flush()
            if row["error"]:
                n_err += 1
            else:
                rh.write(json.dumps(reason) + "\n")
                tok_in += int(row["prompt_tokens"] or 0)
                tok_out += int(row["completion_tokens"] or 0)
                n_flag += int(row["llm_flag"])
            if i % 200 == 0:
                print(f"  {i}/{len(todo)}  {time.time() - t0:.0f}s  errors {n_err}", flush=True)

    wall = time.time() - t0
    n_ok = len(todo) - n_err
    summary = {
        "model": a.model, "endpoint": a.endpoint, "prompt_version": PROMPT_VERSION,
        "max_chars": a.max_chars, "workers": a.workers, "scanned": len(todo), "ok": n_ok,
        "errors": n_err, "flagged": n_flag, "prompt_tokens": tok_in, "completion_tokens": tok_out,
        "wall_s": round(wall, 1), "releases_per_s": round(n_ok / wall, 3) if wall else None,
        "usd_per_release": (round(a.gpu_usd_per_hour * wall / 3600 / n_ok, 6)
                            if a.gpu_usd_per_hour and n_ok else None),
        "skipped_already_done": len(done),
    }
    (out_dir / "run.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1))
    return summary


if __name__ == "__main__":
    main()
