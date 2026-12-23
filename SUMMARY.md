# PyPI watch: last 14 days

Updated 2026-12-23 16:53 UTC. Releases with Python code are scanned within about an hour of upload; OSV labels arrive later, so recent days will move.

| day | releases | scanned | flagged | caught (in OSV) | unconfirmed | missed | taken down first |
|---|---|---|---|---|---|---|---|
| 2026-12-21 | 597 | 556 | 4 | 0 | 4 | 0 | 0 |
| 2026-12-22 | 2390 | 2257 | 31 | 0 | 31 | 0 | 0 |
| 2026-12-23 | 1199 | 1132 | 9 | 0 | 9 | 0 | 4 |
| **total** | 4186 | 3945 | 44 | 0 | 44 | 0 | 4 |

- Flag rate: 1.12% of scanned releases (26 projects).
- Unconfirmed flags (false-positive candidates, not yet in OSV): 44 releases, 26 projects.
- Recall on malware we could download: 0 caught, 0 missed.
- Malware PyPI removed before we could download it: 4 (not in recall).

## Unconfirmed flags

- `agentic-sandboxes` 0.1.0b16 (2026-12-22): exfil_cred_file
- `agentic-sandboxes` 0.1.0b17 (2026-12-22): exfil_cred_file
- `anton-agent` 2.26.12.21.1rc2 (2026-12-22): remote_code_exec
- `anton-agent` 2.26.12.21.1rc3 (2026-12-22): remote_code_exec
- `anton-agent` 2.26.12.21.1rc4 (2026-12-22): remote_code_exec
- `anton-agent` 2.26.12.21.1rc5 (2026-12-23): remote_code_exec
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
- `ethan-agent` 1.0.17 (2026-12-23): shell_download
- `ethan-agent` 1.0.18 (2026-12-23): shell_download
- `exomind` 0.7.3 (2026-12-23): remote_cmd_exec
- `frappe-manager` 1.0.0 (2026-12-22): shell_download
- `intent-flow` 1.0.12 (2026-12-22): shell_download
- `intent-flow` 1.0.13 (2026-12-23): shell_download
- `konduktor-nightly` 0.1.0.dev20261221103945 (2026-12-22): exfil_cred_file
- `llmctl-cli` 0.42.0 (2026-12-22): download_exec, remote_cmd_exec
- `logicpacks` 1.0.30 (2026-12-21): download_exec, remote_cmd_exec, shell_download
- `maxc-cli` 0.12.0 (2026-12-22): exfil_cred_file
- `mcp-fingerprints` 1.6.5 (2026-12-22): exfil_cred_file
- `mcp-for-blender` 2.6.8 (2026-12-22): remote_code_exec
- `mcp-for-blender` 2.7.0 (2026-12-22): remote_code_exec
- `mograder` 0.3.28 (2026-12-23): exfil_cred_file
- `naas-abi-cli` 6.2.1 (2026-12-22): remote_cmd_exec
- `paasta-tools` 1.68.6 (2026-12-23): exfil_hostid
- `pyexocross` 1.1.23 (2026-12-22): download_exec
- `socketsecurity` 2.16.10 (2026-12-22): remote_cmd_exec
- `socketsecurity` 2.16.9 (2026-12-21): remote_cmd_exec
- `spellwarden` 1.43.0 (2026-12-22): download_exec
- `spellwarden` 1.43.1 (2026-12-22): download_exec
- `the-mill` 0.8.26rc1 (2026-12-22): exfil_env_bulk
- `tokensafe` 5.21.0 (2026-12-22): shell_download
- `tokensafe` 5.21.1 (2026-12-23): shell_download
- `turbocore` 0.44.1 (2026-12-22): shell_download
- `verfy` 0.81.0 (2026-12-21): exfil_env_bulk
- `verfy` 0.82.0 (2026-12-23): exfil_env_bulk
