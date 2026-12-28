"""
Hourly PyPI watcher: scan new uploads while they are still online, then check
later which of them OSV lists as malicious.

  run     read the PyPI changelog from the saved serial, download each new
          release's .py files (nothing is installed or executed), scan them with
          the same scanner the held-out days used, and append one row per
          release to <data>/results/YYYY-MM-DD.jsonl.
  report  mark every row from the last N days against OSV's malicious-package
          list and write <data>/SUMMARY.md and <data>/report.json:
            caught        flagged, and OSV lists that version as malicious
            missed        scanned, not flagged, OSV lists it
            taken down    OSV lists it but PyPI removed it before we downloaded
            unconfirmed   flagged, no OSV report (a false-positive candidate
                          until someone reviews it; OSV can lag by days)

Only scan results are stored: names, versions, rule names and file:line
locations. Package files stay in a temp dir that is deleted with the runner.

  python3 -I watch_pypi.py run    --data DIR --work DIR [--rev SHA] [--cap 600]
  python3 -I watch_pypi.py report --data DIR --osv DIR [--days 14]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import shutil
import sys
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

import fetch_pypi as fp  # noqa: E402

WATCH_RULES = "v5"


def norm(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


# ── run: changelog window ────────────────────────────────────────────────────

def _is_release_event(e) -> bool:
    action = e[3] or ""
    return bool(e[1]) and (action.startswith("new release") or action.startswith("add "))


def take_events(events, cap: int) -> list:
    """Events up to (not including) the one that would start release number cap+1.

    The saved serial is the last returned event's serial, so the next run
    continues exactly where this one stopped.
    """
    out, seen = [], set()
    for e in events:
        if _is_release_event(e) and (e[0], e[1]) not in seen:
            if len(seen) >= cap:
                break
            seen.add((e[0], e[1]))
        out.append(e)
    return out


def scan_findings(path: Path, limit: int = 12) -> list[dict]:
    """Strong findings for one extracted release: rule, file, line (no code)."""
    import ast as _ast

    import corpus_scan as cs
    import detector

    files = [(r, s) for r, s in cs.files_from_dir(str(path)) if not cs.TEST_PATH.search(r)]
    mods = []
    for rel, src in files:
        try:
            mods.append((rel, _ast.parse(src)))
        except Exception:
            pass
    out = []
    for rel, f in detector.analyze(mods) if mods else []:
        if f.rule not in detector.WEAK_RULES:
            out.append({"rule": f.rule, "file": rel, "line": f.line})
    return out[:limit]


def _scan_one(item):
    import corpus_scan as cs
    return cs.scan(item, WATCH_RULES, False)


def keep_new_projects(fetched: list, work: Path, keep: Path, per_release: int = 1_000_000,
                      total: int = 150_000_000) -> None:
    """Copy the .py text of brand-new projects into keep/ (one .tar.gz each) so a miss can
    be studied after PyPI removes the package. The workflow uploads keep/ as a private
    Actions artifact that expires in 3 days; it is never committed."""
    import tarfile

    keep.mkdir(parents=True, exist_ok=True)
    used = sum(f.stat().st_size for f in keep.glob("*.tar.gz"))
    for r in fetched:
        if not r.get("new_project") or r.get("status") != "ok" or used > total:
            continue
        src = work / r["path"]
        size = sum(f.stat().st_size for f in src.rglob("*.py") if f.is_file())
        if not size or size > per_release:
            continue
        out = keep / f"{norm(r['name'])}__{r['version']}.tar.gz"
        with tarfile.open(out, "w:gz") as tf:
            for f in src.rglob("*.py"):
                if f.is_file() and not f.is_symlink():
                    tf.add(f, arcname=str(f.relative_to(src)))
        used += out.stat().st_size


def scan_batch(a, data: Path, work: Path, events: list) -> int:
    """Download and scan the releases in these events; append rows; return strong count."""
    recs = list(fp.releases_from_events(events).values())
    with ThreadPoolExecutor(a.workers) as ex:
        fetched = list(ex.map(lambda r: fp.fetch_release(r, work), recs))
    items = [(r["name"], r["version"], str(work / r["path"])) for r in fetched if r.get("status") == "ok"]
    scans = {}
    with ProcessPoolExecutor(a.scan_workers) as ex:
        for item, row in zip(items, ex.map(_scan_one, items)):
            scans[(item[0], item[1])] = row

    now = dt.datetime.now(dt.timezone.utc)
    n_strong = 0
    with (data / "results" / f"{now:%Y-%m-%d}.jsonl").open("a") as fh:
        for r in fetched:
            key = (r["name"], r["version"])
            row = {"name": r["name"], "version": r["version"], "ts": r["ts"], "serial": r["serial"],
                   "lag_min": round((now.timestamp() - r["ts"]) / 60), "new_project": bool(r.get("new_project")),
                   "status": r["status"], "rev": a.rev}
            sc = scans.get(key)
            if sc is not None:
                row.update(n_py=sc.get("n_py", 0), n_bad=sc.get("n_bad", 0))
                if "error" in sc:
                    row["scan_error"] = sc["error"]
                else:
                    row["rules"] = sc["rules_v5"]
                    row["strong"] = bool(sc["strong_v5"])
                    if row["strong"]:
                        n_strong += 1
                        row["findings"] = scan_findings(work / r["path"])
            fh.write(json.dumps(row) + "\n")
    if a.keep:
        keep_new_projects(fetched, work, Path(a.keep))
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True, exist_ok=True)
    return n_strong


def cmd_run(a):
    data, work = Path(a.data), Path(a.work)
    (data / "results").mkdir(parents=True, exist_ok=True)
    work.mkdir(parents=True, exist_ok=True)
    state_path = data / "state.json"
    rpc = fp._rpc()
    if not state_path.exists():
        state_path.write_text(json.dumps({"serial": rpc.changelog_last_serial()}))
        print("first run: starting at the current serial, nothing to scan yet")
        return
    state = json.loads(state_path.read_text())
    serial = state["serial"]
    deadline = time.time() + a.minutes * 60

    # A scan of a three-day-old upload says nothing about catching malware before takedown,
    # so a backlog older than --max-age-hours is skipped (and logged) rather than worked through.
    head = rpc.changelog_since_serial(serial)[:1]
    if head and time.time() - head[0][2] > a.max_age_hours * 3600:
        new_serial = fp.serial_at(int(time.time() - a.max_age_hours * 3600))
        gaps = state.get("gaps", [])
        gaps.append({"from": serial, "to": new_serial, "skipped_events": new_serial - serial,
                     "oldest_age_h": round((time.time() - head[0][2]) / 3600, 1),
                     "at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes")})
        state.update(serial=new_serial, gaps=gaps[-50:])
        state_path.write_text(json.dumps(state))
        serial = new_serial
        print(f"backlog older than {a.max_age_hours}h: skipped {gaps[-1]['skipped_events']} events")

    total = strong = 0
    while time.time() < deadline:
        events = take_events(fp.iter_events(serial), a.cap)
        if not events:  # caught up: wait for new uploads instead of ending the run early
            time.sleep(min(a.poll_seconds, max(0, deadline - time.time())))
            continue
        strong += scan_batch(a, data, work, events)
        total += len(events)
        serial = events[-1][4]
        state["serial"] = serial
        state_path.write_text(json.dumps(state))
        print(f"batch done: serial {serial}, strong so far {strong}", flush=True)
    print(f"{total} events scanned this run, strong {strong}, serial {serial}")


# ── report: OSV cross-check ──────────────────────────────────────────────────

def osv_index(osv_dir: Path) -> dict[str, list[dict]]:
    """normalized name -> [{id, published, versions (set) or None for 'all versions'}]."""
    idx: dict[str, list[dict]] = {}
    for f in (osv_dir / "osv" / "malicious" / "pypi").glob("*/*.json"):
        try:
            d = json.loads(f.read_text())
        except Exception:
            continue
        for aff in d.get("affected", []):
            pkg = aff.get("package", {})
            if pkg.get("ecosystem") != "PyPI":
                continue
            versions = set(aff.get("versions") or [])
            idx.setdefault(norm(pkg.get("name", f.parent.name)), []).append(
                {"id": d.get("id"), "published": d.get("published"), "versions": versions or None})
    return idx


def osv_hit(idx: dict, name: str, version: str) -> dict | None:
    for e in idx.get(norm(name), []):
        if e["versions"] is None or version in e["versions"]:
            return e
    return None


def load_rows(data: Path, days: int) -> list[dict]:
    cutoff = dt.datetime.now(dt.timezone.utc).date() - dt.timedelta(days=days)
    rows: dict[tuple, dict] = {}
    for f in sorted((data / "results").glob("*.jsonl")):
        try:
            if dt.date.fromisoformat(f.stem) < cutoff:
                continue
        except ValueError:
            continue
        for line in f.read_text().splitlines():
            r = json.loads(line)
            r["_day"] = f.stem
            rows[(norm(r["name"]), r["version"])] = r
    return list(rows.values())


def summarize(rows: list[dict], idx: dict, labels: dict | None = None) -> dict:
    labels = labels or {}
    per_day: dict[str, Counter] = {}
    lists: dict[str, list] = {"caught": [], "missed": [], "taken_down": [], "unconfirmed": [], "reviewed_benign": []}
    for r in rows:
        c = per_day.setdefault(r["_day"], Counter())
        c["releases"] += 1
        scanned = r.get("status") == "ok" and "strong" in r
        hit = osv_hit(idx, r["name"], r["version"])
        label = labels.get(f'{r["name"]}=={r["version"]}')
        if scanned:
            c["scanned"] += 1
        if scanned and r["strong"]:
            c["strong"] += 1
            if hit or label == "malicious":
                c["caught"] += 1
                lists["caught"].append(r)
            elif label == "benign":
                c["reviewed_benign"] += 1
                lists["reviewed_benign"].append(r)
            else:
                c["unconfirmed"] += 1
                lists["unconfirmed"].append(r)
        elif scanned and (hit or label == "malicious"):
            c["missed"] += 1
            lists["missed"].append(r)
        if r.get("status") == "unavailable" and hit:
            c["taken_down"] += 1
            lists["taken_down"].append(r)
    return {"per_day": {d: dict(c) for d, c in sorted(per_day.items())}, "lists": lists, "rows": rows}


def render(summary: dict, days: int) -> str:
    total = Counter()
    for c in summary["per_day"].values():
        total.update(c)
    projects = lambda key: len({norm(r["name"]) for r in summary["lists"][key]})  # noqa: E731
    out = [f"# PyPI watch: last {days} days", "",
           f"Updated {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M} UTC. Releases with Python code are scanned "
           "within about an hour of upload; OSV labels arrive later, so recent days will move.", "",
           "| day | releases | scanned | flagged | caught (in OSV) | unconfirmed | missed | taken down first |",
           "|---|---|---|---|---|---|---|---|"]
    for d, c in summary["per_day"].items():
        out.append(f"| {d} | {c.get('releases', 0)} | {c.get('scanned', 0)} | {c.get('strong', 0)} | "
                   f"{c.get('caught', 0)} | {c.get('unconfirmed', 0)} | {c.get('missed', 0)} | {c.get('taken_down', 0)} |")
    out.append(f"| **total** | {total['releases']} | {total['scanned']} | {total['strong']} | {total['caught']} | "
               f"{total['unconfirmed']} | {total['missed']} | {total['taken_down']} |")
    lags = sorted(r["lag_min"] for r in summary.get("rows", []) if "lag_min" in r)
    if lags:
        out.insert(5, f"Scan delay after upload: median {lags[len(lags) // 2]} min, "
                      f"90th percentile {lags[int(len(lags) * 0.9)]} min ({len(lags)} releases measured).\n")
    gaps = summary.get("gaps", [])
    if gaps:
        out.insert(5, f"Gaps (backlog skipped because the watcher fell behind): {len(gaps)}, most recent "
                      f"{gaps[-1]['at']} ({gaps[-1]['skipped_events']} events, oldest {gaps[-1]['oldest_age_h']} h old).\n")
    sc = total["scanned"] or 1
    out += ["", f"- Flag rate: {total['strong'] / sc:.2%} of scanned releases "
                f"({projects('caught') + projects('unconfirmed') + projects('reviewed_benign')} projects).",
            f"- Unconfirmed flags (false-positive candidates, not yet in OSV): {total['unconfirmed']} releases, "
            f"{projects('unconfirmed')} projects.",
            f"- Recall on malware we could download: {total['caught']} caught, {total['missed']} missed.",
            f"- Malware PyPI removed before we could download it: {total['taken_down']} (not in recall).", ""]
    for key, title in (("caught", "Caught"), ("missed", "Missed"), ("unconfirmed", "Unconfirmed flags")):
        rows = summary["lists"][key]
        if not rows:
            continue
        out += [f"## {title}", ""]
        for r in sorted(rows, key=lambda r: (r["name"], r["version"]))[:60]:
            rules = ", ".join(sorted({f["rule"] for f in r.get("findings", [])})) or "-"
            out.append(f"- `{r['name']}` {r['version']} ({r['_day']}): {rules}")
        out.append("")
    return "\n".join(out)


def cmd_report(a):
    data = Path(a.data)
    labels_path = data / "labels.json"
    labels = json.loads(labels_path.read_text()) if labels_path.exists() else {}
    summary = summarize(load_rows(data, a.days), osv_index(Path(a.osv)), labels)
    st = data / "state.json"
    summary["gaps"] = json.loads(st.read_text()).get("gaps", []) if st.exists() else []
    (data / "SUMMARY.md").write_text(render(summary, a.days))
    slim = {"per_day": summary["per_day"],
            "lists": {k: [{"name": r["name"], "version": r["version"], "day": r["_day"]} for r in v]
                      for k, v in summary["lists"].items()}}
    (data / "report.json").write_text(json.dumps(slim, indent=1))
    print((data / "SUMMARY.md").read_text()[:1500])


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--data", required=True)
    r.add_argument("--work", required=True)
    r.add_argument("--rev", default="")
    r.add_argument("--cap", type=int, default=200, help="most releases handled per batch")
    r.add_argument("--minutes", type=float, default=38, help="keep taking batches until this long has passed")
    r.add_argument("--poll-seconds", type=int, default=120, help="wait this long when caught up")
    r.add_argument("--keep", default="", help="directory for 3-day copies of new-project uploads")
    r.add_argument("--max-age-hours", type=float, default=3, help="skip a backlog older than this")
    r.add_argument("--workers", type=int, default=8)
    r.add_argument("--scan-workers", type=int, default=2)
    q = sub.add_parser("report")
    q.add_argument("--data", required=True)
    q.add_argument("--osv", required=True, help="checkout of ossf/malicious-packages")
    q.add_argument("--days", type=int, default=14)
    a = p.parse_args()
    {"run": cmd_run, "report": cmd_report}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
