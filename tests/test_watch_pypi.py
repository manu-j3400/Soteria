"""PyPI watcher: changelog windowing, OSV matching, daily summary."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend" / "eval_pypi"))

import watch_pypi as w  # noqa: E402


def ev(name, version, serial, action="new release"):
    return (name, version, 1_700_000_000 + serial, action, serial)


def test_take_events_stops_before_the_release_over_the_cap():
    events = [ev("a", "1", 1), ev("a", "1", 2, "add source file a-1.tar.gz"), ev("b", "1", 3),
              ev("c", "1", 4), ev("c", "1", 5, "add py3 file c-1.whl")]
    got = w.take_events(iter(events), cap=2)
    assert [e[4] for e in got] == [1, 2, 3]  # c is the third release: left for the next run
    assert w.take_events(iter(events), cap=10) == events


def test_take_events_keeps_non_release_events():
    events = [ev("a", "", 1, "create"), ev("a", "1", 2), ev("a", "", 3, "update description")]
    assert w.take_events(iter(events), cap=1) == events


def write_osv(root, name, versions, vid="MAL-2026-1"):
    d = root / "osv" / "malicious" / "pypi" / name
    d.mkdir(parents=True)
    aff = {"package": {"ecosystem": "PyPI", "name": name}}
    if versions:
        aff["versions"] = versions
    (d / f"{vid}.json").write_text(json.dumps({"id": vid, "published": "2026-12-01T00:00:00Z", "affected": [aff]}))


def test_osv_match_is_per_version_and_name_normalized(tmp_path):
    write_osv(tmp_path, "My_Pkg", ["1.0", "1.1"])
    write_osv(tmp_path, "all-versions", None, "MAL-2026-2")
    idx = w.osv_index(tmp_path)
    assert w.osv_hit(idx, "my-pkg", "1.0")
    assert w.osv_hit(idx, "my.pkg", "2.0") is None  # litellm case: same name, other version
    assert w.osv_hit(idx, "All_Versions", "9.9")
    assert w.osv_hit(idx, "other", "1") is None


def row(name, version, day="2026-12-20", status="ok", strong=False, rules=None):
    r = {"name": name, "version": version, "_day": day, "status": status}
    if status == "ok":
        r.update(strong=strong, rules=rules or {})
    if strong:
        r["findings"] = [{"rule": "download_exec", "file": "x.py", "line": 3}]
    return r


def test_summary_buckets(tmp_path):
    write_osv(tmp_path, "evil", ["1.0"])
    write_osv(tmp_path, "sneaky", ["1.0"], "MAL-2026-3")
    write_osv(tmp_path, "gone", ["0.1"], "MAL-2026-4")
    idx = w.osv_index(tmp_path)
    rows = [row("evil", "1.0", strong=True), row("sneaky", "1.0", strong=False),
            row("gone", "0.1", status="unavailable"), row("tool", "2.0", strong=True),
            row("fine", "1.0"), row("tool2", "1.0", strong=True)]
    s = w.summarize(rows, idx, labels={"tool2==1.0": "benign"})
    c = s["per_day"]["2026-12-20"]
    assert (c["scanned"], c["strong"], c["caught"], c["missed"], c["taken_down"],
            c["unconfirmed"], c["reviewed_benign"]) == (5, 3, 1, 1, 1, 1, 1)
    md = w.render(s, 14)
    assert "`evil` 1.0" in md and "## Missed" in md and "`sneaky`" in md


def test_scan_findings_reports_rule_and_line_without_code(tmp_path):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from detection_samples import MALICIOUS_LIVE

    (tmp_path / "setup.py").write_text(MALICIOUS_LIVE["socket_dup2_shell"])
    found = w.scan_findings(tmp_path)
    assert found and set(found[0]) == {"rule", "file", "line"}


def test_summary_reports_scan_delay_and_gaps():
    rows = [dict(row("a", "1"), lag_min=10), dict(row("b", "1"), lag_min=50)]
    s = w.summarize(rows, {})
    s["gaps"] = [{"at": "2026-12-24T10:00+00:00", "skipped_events": 5000, "oldest_age_h": 72.0}]
    md = w.render(s, 14)
    assert "median 50 min" in md and "5000 events" in md


def test_keep_new_projects_copies_only_small_new_project_py_files(tmp_path):
    import tarfile

    work, keep = tmp_path / "work", tmp_path / "keep"
    for name, text in (("newpkg", "print(1)"), ("oldpkg", "print(2)"), ("bigpkg", "x" * 2000)):
        d = work / name / "1.0"
        d.mkdir(parents=True)
        (d / "setup.py").write_text(text)
        (d / "README.md").write_text("not python")
    fetched = [{"name": "NewPkg", "version": "1.0", "path": "newpkg/1.0", "status": "ok", "new_project": True},
               {"name": "oldpkg", "version": "1.0", "path": "oldpkg/1.0", "status": "ok", "new_project": False},
               {"name": "bigpkg", "version": "1.0", "path": "bigpkg/1.0", "status": "ok", "new_project": True},
               {"name": "gone", "version": "1.0", "path": "gone/1.0", "status": "unavailable", "new_project": True}]
    w.keep_new_projects(fetched, work, keep, per_release=1000)
    files = sorted(p.name for p in keep.iterdir())
    assert files == ["newpkg__1.0.tar.gz"]
    with tarfile.open(keep / files[0]) as tf:
        assert tf.getnames() == ["setup.py"]  # .py only, never the README
