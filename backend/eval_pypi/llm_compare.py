"""
Where do the LLM and the dataflow rules disagree? Run after llm_scan.py and
dataflow_scan.py on the same dataset.

Prints a 2x2 of LLM verdict vs a rule (df_strong by default) over all
releases and over the known-malicious ones, and writes the releases each one
flags alone to <data>/scores/llm/disagreements.csv for hand review (with the
LLM's reason and the rules that fired).

Usage:
  python3 -I llm_compare.py --data ~/soteria_pypi_eval --tag baseline
  python3 -I llm_compare.py --data ~/soteria_malware_samples --tag baseline --rule df_any
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from features import read_jsonl  # noqa: E402
from precision import add_derived  # noqa: E402


def crosstab(df: pd.DataFrame, rule: str) -> dict[str, int]:
    llm, r = df["llm_flag"] > 0, df[rule] > 0
    return {"both": int((llm & r).sum()), "llm_only": int((llm & ~r).sum()),
            "rule_only": int((~llm & r).sum()), "neither": int((~llm & ~r).sum())}


def main(argv: list[str] | None = None) -> dict:
    p = argparse.ArgumentParser()
    p.add_argument("--data", default="~/soteria_pypi_eval")
    p.add_argument("--tag", default="baseline", help="scores/<tag>/ holding the model's packages csv")
    p.add_argument("--rule", default="df_strong")
    a = p.parse_args(argv)

    root = Path(a.data).expanduser()
    sdir = root / "scores" / a.tag
    src = sdir / "packages_crosschecked.csv"
    if not src.exists():  # malware sets are not crosschecked: every row is malicious
        src = sdir / "packages.csv"
    df = add_derived(pd.read_csv(src, dtype={"version": str}), root)
    if "llm_flag" not in df:
        sys.exit(f"no LLM scores under {root / 'scores' / 'llm'}; run llm_scan.py first")
    if a.rule not in df:
        sys.exit(f"rule {a.rule} not available (is scores/dataflow/packages.csv there?)")

    out = {"rule": a.rule, "all": crosstab(df, a.rule)}
    if "known_malicious" in df:
        km = df[df["known_malicious"].fillna("") != ""]
        out["known_malicious"] = crosstab(km, a.rule)

    reasons = {}
    rpath = root / "scores" / "llm" / "reasons.jsonl"
    if rpath.exists():
        reasons = {(r["name"], r["version"]): r["reason"] for r in read_jsonl(rpath)}
    df_rules = df.attrs.get("df_rules", [])
    llm, r = df["llm_flag"] > 0, df[a.rule] > 0
    dis = df[llm ^ r].copy()
    dis["flagged_by"] = ["llm" if f else a.rule for f in (dis["llm_flag"] > 0)]
    dis["llm_reason"] = [reasons.get(k, "") for k in zip(dis["name"], dis["version"])]
    dis["rules_fired"] = [",".join(c for c in df_rules if row[c] > 0) for _, row in dis.iterrows()]
    cols = ["name", "version", "flagged_by", "llm_conf", "llm_reason", "rules_fired"]
    if "known_malicious" in dis:
        cols.insert(3, "known_malicious")
    dis[cols].sort_values(["flagged_by", "llm_conf"], ascending=[True, False]).to_csv(
        root / "scores" / "llm" / "disagreements.csv", index=False)
    out["disagreements"] = len(dis)

    run = root / "scores" / "llm" / "run.json"
    if run.exists():
        out["llm_run"] = json.loads(run.read_text())
    print(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    main()
