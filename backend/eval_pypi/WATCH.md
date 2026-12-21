# PyPI watch

An hourly GitHub Actions job (`.github/workflows/pypi-watch.yml`) scans new PyPI
uploads about an hour after they appear, while malware is still online. A daily
job (`pypi-watch-report.yml`) marks the last 14 days against OSV's malicious
package list.

Results live on the `watch-data` branch, never on `main` (so nothing here
triggers a deploy):

- `results/YYYY-MM-DD.jsonl`: one row per release (rules, file:line of strong findings, detector commit)
- `SUMMARY.md`, `report.json`: per-day table of caught / missed / unconfirmed / taken down first
- `state.json`: the PyPI changelog serial where the next run starts
- `labels.json` (optional): `{"name==version": "benign" | "malicious"}` for flags you reviewed

How to read the report:

- **caught**: flagged, and OSV lists that version as malicious
- **missed**: scanned, not flagged, OSV lists it
- **unconfirmed**: flagged, no OSV report yet. A false-positive candidate until reviewed; OSV can lag by days
- **taken down first**: OSV lists it, but PyPI removed it before we downloaded it (not counted in recall)

Safety: archives are opened with zipfile/tarfile only, nothing is installed or
imported, only `.py` text is extracted into the runner's temp dir, and only scan
results are saved. Same rules as `fetch_pypi.py`.

Run it by hand: `python3 -I watch_pypi.py run --data DIR --work DIR` (starts at the
current serial if `DIR/state.json` is missing), then `watch_pypi.py report --data DIR --osv CHECKOUT`.
