# PyPI watch: last 14 days

Updated 2026-12-22 17:15 UTC. Releases with Python code are scanned within about an hour of upload; OSV labels arrive later, so recent days will move.

| day | releases | scanned | flagged | caught (in OSV) | unconfirmed | missed | taken down first |
|---|---|---|---|---|---|---|---|
| 2026-12-21 | 597 | 556 | 4 | 0 | 4 | 0 | 0 |
| 2026-12-22 | 1793 | 1692 | 26 | 0 | 26 | 0 | 0 |
| **total** | 2390 | 2248 | 30 | 0 | 30 | 0 | 0 |

- Flag rate: 1.33% of scanned releases (21 projects).
- Unconfirmed flags (false-positive candidates, not yet in OSV): 30 releases, 21 projects.
- Recall on malware we could download: 0 caught, 0 missed.
- Malware PyPI removed before we could download it: 0 (not in recall).

## Unconfirmed flags

- `agentic-sandboxes` 0.1.0b16 (2026-12-22): exfil_cred_file
- `anton-agent` 2.26.12.21.1rc2 (2026-12-22): remote_code_exec
- `anton-agent` 2.26.12.21.1rc3 (2026-12-22): remote_code_exec
- `claude-china` 0.7.0 (2026-12-22): shell_download
- `clearcote` 0.78.0 (2026-12-22): install_beacon
- `dinkster-supervisor` 0.0.19.dev1865 (2026-12-21): exfil_env_bulk
- `dinkster-supervisor` 0.0.19.dev1866 (2026-12-22): exfil_env_bulk
- `dinkster-supervisor` 0.0.19.dev1867 (2026-12-22): exfil_env_bulk
- `dinkster-supervisor` 0.0.19.dev1868 (2026-12-22): exfil_env_bulk
- `dinkster-supervisor` 0.0.19.dev1869 (2026-12-22): exfil_env_bulk
- `dinkster-supervisor` 0.0.19.dev1870 (2026-12-22): exfil_env_bulk
- `dinkster-supervisor` 0.0.19.dev1871 (2026-12-22): exfil_env_bulk
- `doc-redaction` 2.11.2 (2026-12-22): shell_download
- `ethan-agent` 1.0.16 (2026-12-22): shell_download
- `frappe-manager` 1.0.0 (2026-12-22): shell_download
- `intent-flow` 1.0.12 (2026-12-22): shell_download
- `konduktor-nightly` 0.1.0.dev20261221103945 (2026-12-22): exfil_cred_file
- `llmctl-cli` 0.42.0 (2026-12-22): download_exec, remote_cmd_exec
- `logicpacks` 1.0.30 (2026-12-21): download_exec, remote_cmd_exec, shell_download
- `maxc-cli` 0.12.0 (2026-12-22): exfil_cred_file
- `mcp-for-blender` 2.6.8 (2026-12-22): remote_code_exec
- `mcp-for-blender` 2.7.0 (2026-12-22): remote_code_exec
- `pyexocross` 1.1.23 (2026-12-22): download_exec
- `socketsecurity` 2.16.10 (2026-12-22): remote_cmd_exec
- `socketsecurity` 2.16.9 (2026-12-21): remote_cmd_exec
- `spellwarden` 1.43.0 (2026-12-22): download_exec
- `the-mill` 0.8.26rc1 (2026-12-22): exfil_env_bulk
- `tokensafe` 5.21.0 (2026-12-22): shell_download
- `turbocore` 0.44.1 (2026-12-22): shell_download
- `verfy` 0.81.0 (2026-12-21): exfil_env_bulk
