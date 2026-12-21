# PyPI watch: last 14 days

Updated 2026-12-21 19:29 UTC. Releases with Python code are scanned within about an hour of upload; OSV labels arrive later, so recent days will move.

| day | releases | scanned | flagged | caught (in OSV) | unconfirmed | missed | taken down first |
|---|---|---|---|---|---|---|---|
| 2026-12-21 | 600 | 558 | 4 | 0 | 4 | 0 | 0 |
| **total** | 600 | 558 | 4 | 0 | 4 | 0 | 0 |

- Flag rate: 0.72% of scanned releases (4 projects).
- Unconfirmed flags (false-positive candidates, not yet in OSV): 4 releases, 4 projects.
- Recall on malware we could download: 0 caught, 0 missed.
- Malware PyPI removed before we could download it: 0 (not in recall).

## Unconfirmed flags

- `dinkster-supervisor` 0.0.19.dev1865 (2026-12-21): exfil_env_bulk
- `logicpacks` 1.0.30 (2026-12-21): download_exec, remote_cmd_exec, shell_download
- `socketsecurity` 2.16.9 (2026-12-21): remote_cmd_exec
- `verfy` 0.81.0 (2026-12-21): exfil_env_bulk
