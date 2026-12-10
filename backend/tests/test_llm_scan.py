"""
Unit tests for backend/eval_pypi/llm_scan.py and llm_compare.py.

Run from project root:
    python3 -m pytest backend/tests/test_llm_scan.py

A tiny OpenAI-compatible server runs in a thread and answers from a lookup
table, so no model or network is needed. Package trees are synthetic and
written to tmp_path; they are read as text, never imported.
"""
from __future__ import annotations

import json
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pandas as pd
import pytest

EVAL = Path(__file__).resolve().parent.parent / "eval_pypi"
if str(EVAL) not in sys.path:
    sys.path.insert(0, str(EVAL))

import llm_compare  # noqa: E402
import llm_scan  # noqa: E402
import precision  # noqa: E402


@pytest.fixture(autouse=True)
def clear_rate_limits():
    """Override the conftest fixture: these tests don't touch middleware.app."""
    yield


class FakeLLM:
    """Answers by package name found in the prompt. 'fail' packages get HTTP 500."""

    def __init__(self, answers: dict[str, str]):
        self.answers = answers
        self.requests: list[dict] = []
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                fake.requests.append({"path": self.path, "body": body,
                                      "auth": self.headers.get("Authorization")})
                prompt = body["messages"][1]["content"]
                name = prompt.split("\n", 1)[0].split()[1]
                text = fake.answers.get(name, '{"verdict": "benign", "confidence": 0.1, "reason": "plain"}')
                if text == "fail":
                    self.send_response(500)
                    self.end_headers()
                    return
                out = json.dumps({"choices": [{"message": {"content": text}}],
                                  "usage": {"prompt_tokens": len(prompt) // 4, "completion_tokens": 20}})
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(out.encode())

            def log_message(self, *args):
                pass

        self.server = HTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_port}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self):
        self.server.shutdown()


@pytest.fixture
def fake_llm():
    servers = []

    def make(answers):
        s = FakeLLM(answers)
        servers.append(s)
        return s
    yield make
    for s in servers:
        s.close()


def write_pkg(root: Path, name: str, version: str, files: dict[str, str]) -> dict:
    rel = f"pkgs/{name}-{version}"
    for path, src in files.items():
        f = root / rel / f"{name}-{version}" / path
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(src)
    return {"name": name, "version": version, "path": rel, "status": "ok"}


@pytest.fixture
def dataset(tmp_path: Path) -> Path:
    recs = [
        write_pkg(tmp_path, "goodlib", "1.0", {
            "setup.py": "from setuptools import setup\nsetup(name='goodlib')\n",
            "goodlib/__init__.py": "from .core import add\n",
            "goodlib/core.py": "def add(a, b):\n    return a + b\n",
            "tests/test_core.py": "SECRET_TEST_MARKER = 1\n",
        }),
        write_pkg(tmp_path, "badlib", "0.1", {
            "setup.py": "import os, urllib.request\n# fetches and runs a payload at install\n",
            "badlib/__init__.py": "",
        }),
        write_pkg(tmp_path, "sdklib", "2.0", {
            "setup.py": "from setuptools import setup\nsetup(name='sdklib')\n",
            "sdklib/__init__.py": "import os\nKEY = os.environ.get('SDKLIB_API_KEY')\n",
        }),
    ]
    (tmp_path / "manifest.jsonl").write_text("".join(json.dumps(r) + "\n" for r in recs))
    return tmp_path


# --- prompt building -------------------------------------------------------

def test_context_puts_install_time_first_and_skips_tests(dataset: Path):
    rec = {"name": "goodlib", "version": "1.0", "path": "pkgs/goodlib-1.0"}
    body, truncated, n = llm_scan.build_context(rec, dataset, 10_000)
    assert body.startswith("Package: goodlib 1.0\n")
    assert body.index("setup.py") < body.index("core.py")
    assert body.index("goodlib/__init__.py") < body.index("core.py")
    assert "SECRET_TEST_MARKER" not in body
    assert not truncated and n == 3


def test_context_truncates_to_budget(tmp_path: Path):
    rec = write_pkg(tmp_path, "biglib", "1.0", {
        "setup.py": "x = 1\n" * 50,
        "biglib/huge.py": "y = 2\n" * 5000,
    })
    body, truncated, _ = llm_scan.build_context(rec, tmp_path, 2000)
    assert truncated
    assert len(body) <= 2000 + len("\n[... cut ...]\n")
    assert "setup.py" in body


# --- parsing the answer ----------------------------------------------------

@pytest.mark.parametrize("text,flag,conf", [
    ('{"verdict": "malicious", "confidence": 0.93, "reason": "downloads and execs"}', 1, 0.93),
    ('Sure.\n```json\n{"verdict": "benign", "confidence": 0.8, "reason": "sdk"}\n```', 0, 0.8),
    ('{"verdict": "MALICIOUS", "confidence": "high"}', 1, 0.0),
    ('{"verdict": "malicious", "confidence": 7}', 1, 1.0),
    ("Verdict: malicious. It steals tokens.", 1, 0.5),
    ("I cannot determine this.", 0, 0.0),
    ("", 0, 0.0),
])
def test_parse_verdict(text: str, flag: int, conf: float):
    f, c, _ = llm_scan.parse_verdict(text)
    assert (f, c) == (flag, conf)


# --- a full run against the fake server -------------------------------------

def read_rows(dataset: Path) -> pd.DataFrame:
    return pd.read_csv(dataset / "scores" / "llm" / "packages.csv", dtype={"version": str},
                       keep_default_na=False)


def test_scan_writes_verdicts_and_cost(dataset: Path, fake_llm):
    llm = fake_llm({"badlib": '{"verdict": "malicious", "confidence": 0.9, "reason": "install-time fetch"}'})
    summary = llm_scan.main(["--data", str(dataset), "--endpoint", llm.url, "--workers", "2",
                             "--gpu-usd-per-hour", "1.2", "--api-key", "k"])
    rows = read_rows(dataset).set_index("name")
    assert rows.loc["badlib", "llm_flag"] == 1
    assert rows.loc["goodlib", "llm_flag"] == 0
    assert summary["ok"] == 3 and summary["flagged"] == 1 and summary["errors"] == 0
    assert summary["usd_per_release"] is not None
    assert llm.requests[0]["path"] == "/v1/chat/completions"
    assert llm.requests[0]["auth"] == "Bearer k"
    assert llm.requests[0]["body"]["temperature"] == 0
    reasons = [json.loads(x) for x in (dataset / "scores/llm/reasons.jsonl").read_text().splitlines()]
    assert {"name": "badlib", "version": "0.1", "reason": "install-time fetch"} in reasons


def test_scan_resumes_and_retries_errors(dataset: Path, fake_llm, monkeypatch):
    monkeypatch.setattr(llm_scan.time, "sleep", lambda s: None)
    first = fake_llm({"sdklib": "fail"})
    s1 = llm_scan.main(["--data", str(dataset), "--endpoint", first.url, "--workers", "1"])
    assert s1["errors"] == 1
    assert read_rows(dataset).set_index("name").loc["sdklib", "error"] != ""

    second = fake_llm({})
    s2 = llm_scan.main(["--data", str(dataset), "--endpoint", second.url, "--workers", "1"])
    assert s2["scanned"] == 1 and s2["skipped_already_done"] == 2
    assert len(second.requests) == 1
    rows = read_rows(dataset)
    assert len(rows) == 3 and (rows["error"] == "").all()


def test_client_error_is_not_retried(dataset: Path, monkeypatch):
    calls = []

    def fake_urlopen(req, timeout):
        calls.append(req)
        raise llm_scan.urllib.error.HTTPError(req.full_url, 400, "bad", {}, None)

    monkeypatch.setattr(llm_scan.urllib.request, "urlopen", fake_urlopen)
    with pytest.raises(RuntimeError):
        llm_scan.ask("http://x", "m", "body", None, 5, 10)
    assert len(calls) == 1


# --- precision.py and llm_compare.py integration ----------------------------

def scored_frame() -> pd.DataFrame:
    return pd.DataFrame({
        "name": ["goodlib", "badlib", "sdklib"], "version": ["1.0", "0.1", "2.0"],
        "n_flagged": [0, 1, 1], "risk_cats": ["", "", "api_key"],
        "known_malicious": ["", "MAL-1", ""],
    })


def write_dataflow(dataset: Path):
    d = dataset / "scores" / "dataflow"
    d.mkdir(parents=True)
    cols = {r: [0, 0, 0] for r in precision.DF_RULES}
    cols["download_exec"] = [0, 0, 1]   # rules flag sdklib only
    pd.DataFrame({"name": ["goodlib", "badlib", "sdklib"], "version": ["1.0", "0.1", "2.0"],
                  **cols, "df_install": [0, 0, 1]}).to_csv(d / "packages.csv", index=False)


def test_precision_adds_llm_rules(dataset: Path, fake_llm):
    write_dataflow(dataset)
    llm = fake_llm({"badlib": '{"verdict": "malicious", "confidence": 0.9, "reason": "r"}'})
    llm_scan.main(["--data", str(dataset), "--endpoint", llm.url])
    df = precision.add_derived(scored_frame(), dataset).set_index("name")
    assert df["llm_flag"].to_dict() == {"goodlib": 0, "badlib": 1, "sdklib": 0}
    assert df["llm_and_df"].sum() == 0
    assert df["llm_or_df"].to_dict() == {"goodlib": 0, "badlib": 1, "sdklib": 1}
    assert {"llm", "llm_and_df", "llm_or_df"} <= set(precision.RULES)


def test_precision_without_dataflow_still_merges_llm(dataset: Path, fake_llm):
    llm = fake_llm({})
    llm_scan.main(["--data", str(dataset), "--endpoint", llm.url])
    df = precision.add_derived(scored_frame(), dataset)
    assert "llm_flag" in df and "llm_and_df" not in df


def test_compare_reports_disagreements(dataset: Path, fake_llm):
    write_dataflow(dataset)
    sdir = dataset / "scores" / "baseline"
    sdir.mkdir(parents=True)
    scored_frame().to_csv(sdir / "packages_crosschecked.csv", index=False)
    llm = fake_llm({"badlib": '{"verdict": "malicious", "confidence": 0.9, "reason": "install-time fetch"}'})
    llm_scan.main(["--data", str(dataset), "--endpoint", llm.url])

    out = llm_compare.main(["--data", str(dataset), "--tag", "baseline"])
    assert out["all"] == {"both": 0, "llm_only": 1, "rule_only": 1, "neither": 1}
    assert out["known_malicious"] == {"both": 0, "llm_only": 1, "rule_only": 0, "neither": 0}
    dis = pd.read_csv(dataset / "scores" / "llm" / "disagreements.csv", dtype={"version": str})
    assert set(dis["name"]) == {"badlib", "sdklib"}
    row = dis.set_index("name").loc["sdklib"]
    assert row["flagged_by"] == "df_strong" and row["rules_fired"] == "download_exec"
    assert dis.set_index("name").loc["badlib", "llm_reason"] == "install-time fetch"
