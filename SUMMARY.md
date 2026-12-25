# PyPI watch: last 14 days

Updated 2026-12-25 16:53 UTC. Releases with Python code are scanned within about an hour of upload; OSV labels arrive later, so recent days will move.

| day | releases | scanned | flagged | caught (in OSV) | unconfirmed | missed | taken down first |
Gaps (backlog skipped because the watcher fell behind): 2, most recent 2026-12-25T10:29+00:00 (-571 events, oldest 3.4 h old).

Scan delay after upload: median 180 min, 90th percentile 219 min (1646 releases measured).

|---|---|---|---|---|---|---|---|
| 2026-12-21 | 596 | 555 | 4 | 0 | 4 | 0 | 0 |
| 2026-12-22 | 2390 | 2257 | 31 | 0 | 31 | 0 | 0 |
| 2026-12-23 | 2393 | 2237 | 19 | 0 | 19 | 0 | 21 |
| 2026-12-24 | 2397 | 2252 | 13 | 0 | 13 | 0 | 2 |
| 2026-12-25 | 2246 | 2116 | 13 | 0 | 13 | 0 | 6 |
| **total** | 10022 | 9417 | 80 | 0 | 80 | 0 | 29 |

- Flag rate: 0.85% of scanned releases (49 projects).
- Unconfirmed flags (false-positive candidates, not yet in OSV): 80 releases, 49 projects.
- Recall on malware we could download: 0 caught, 0 missed.
- Malware PyPI removed before we could download it: 29 (not in recall).

## Unconfirmed flags

- `agenium-manager` 0.30.0 (2026-12-23): remote_cmd_exec
- `agentic-sandboxes` 0.1.0b16 (2026-12-22): exfil_cred_file
- `agentic-sandboxes` 0.1.0b17 (2026-12-22): exfil_cred_file
- `anton-agent` 2.26.12.21.1rc2 (2026-12-22): remote_code_exec
- `anton-agent` 2.26.12.21.1rc3 (2026-12-22): remote_code_exec
- `anton-agent` 2.26.12.21.1rc4 (2026-12-22): remote_code_exec
- `anton-agent` 2.26.12.21.1rc5 (2026-12-23): remote_code_exec
- `anton-agent` 2.26.12.21.1rc6 (2026-12-24): remote_code_exec
- `arctis-sound-manager` 1.7.23 (2026-12-23): remote_cmd_exec
- `arxyne` 0.21.0 (2026-12-23): exfil_cred_file
- `autoinference-utils` 0.3.7 (2026-12-25): remote_cmd_exec
- `chkit-py` 0.4.0 (2026-12-23): exfil_hostid
- `claude-china` 0.7.0 (2026-12-22): shell_download
- `clearcote` 0.78.0 (2026-12-22): install_beacon
- `daecore` 0.3.11 (2026-12-24): obfuscated_payload
- `dinary` 1.15.0 (2026-12-23): shell_download
- `dinary` 1.15.1 (2026-12-24): shell_download
- `dinary` 1.15.2 (2026-12-24): shell_download
- `dinary` 1.15.3 (2026-12-24): shell_download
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
- `exomind` 0.7.4 (2026-12-24): remote_cmd_exec
- `exomind` 0.7.5 (2026-12-24): remote_cmd_exec
- `fastws-cli` 0.0.50 (2026-12-24): shell_download
- `fastws-cli` 0.0.51 (2026-12-25): shell_download
- `frappe-manager` 1.0.0 (2026-12-22): shell_download
- `fundev` 4.4.0 (2026-12-23): remote_cmd_exec
- `galois` 0.5.1 (2026-12-24): remote_code_exec
- `intent-flow` 1.0.12 (2026-12-22): shell_download
- `intent-flow` 1.0.13 (2026-12-23): shell_download
- `konduktor-nightly` 0.1.0.dev20261221103945 (2026-12-22): exfil_cred_file
- `llmctl-cli` 0.42.0 (2026-12-22): download_exec, remote_cmd_exec
- `logicpacks` 1.0.30 (2026-12-21): download_exec, remote_cmd_exec, shell_download
- `magehand` 0.94.5 (2026-12-25): remote_cmd_exec
- `maxc-cli` 0.12.0 (2026-12-22): exfil_cred_file
- `mcli-framework` 8.0.76 (2026-12-23): remote_code_exec
- `mcp-fingerprints` 1.6.5 (2026-12-22): exfil_cred_file
- `mcp-for-blender` 2.6.8 (2026-12-22): remote_code_exec
- `mcp-for-blender` 2.7.0 (2026-12-22): remote_code_exec
- `medharness` 0.114.1 (2026-12-25): exfil_env_bulk, remote_cmd_exec
- `microharness` 0.9.0 (2026-12-25): exfil_cred_file
- `mograder` 0.3.28 (2026-12-23): exfil_cred_file
- `molass-legacy` 1.7.7 (2026-12-25): remote_code_exec
- `musubi-client` 0.28.1 (2026-12-24): remote_cmd_exec
- `mythril-agent-skills` 0.3.6 (2026-12-25): shell_download
- `naas-abi-cli` 6.2.1 (2026-12-22): remote_cmd_exec
- `optics-framework` 1.11.8b1 (2026-12-23): remote_cmd_exec
- `paasta-tools` 1.68.6 (2026-12-23): exfil_hostid
- `pandrator` 0.20.0 (2026-12-25): download_exec, remote_cmd_exec, shell_download
- `pandrator` 0.20.6 (2026-12-25): download_exec, remote_cmd_exec, shell_download
