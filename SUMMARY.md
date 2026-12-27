# PyPI watch: last 14 days

Updated 2026-12-27 16:39 UTC. Releases with Python code are scanned within about an hour of upload; OSV labels arrive later, so recent days will move.

| day | releases | scanned | flagged | caught (in OSV) | unconfirmed | missed | taken down first |
Gaps (backlog skipped because the watcher fell behind): 11, most recent 2026-12-27T14:36+00:00 (9359 events, oldest 8.3 h old).

Scan delay after upload: median 178 min, 90th percentile 208 min (10134 releases measured).

|---|---|---|---|---|---|---|---|
| 2026-12-21 | 596 | 555 | 4 | 0 | 4 | 0 | 0 |
| 2026-12-22 | 2390 | 2257 | 31 | 0 | 31 | 0 | 0 |
| 2026-12-23 | 2393 | 2237 | 19 | 0 | 19 | 0 | 21 |
| 2026-12-24 | 2397 | 2252 | 13 | 0 | 13 | 0 | 2 |
| 2026-12-25 | 4212 | 3968 | 30 | 0 | 30 | 0 | 6 |
| 2026-12-26 | 3571 | 3387 | 33 | 0 | 33 | 0 | 2 |
| 2026-12-27 | 2951 | 2802 | 26 | 0 | 26 | 4 | 2 |
| **total** | 18510 | 17458 | 156 | 0 | 156 | 4 | 33 |

- Flag rate: 0.89% of scanned releases (86 projects).
- Unconfirmed flags (false-positive candidates, not yet in OSV): 156 releases, 86 projects.
- Recall on malware we could download: 0 caught, 4 missed.
- Malware PyPI removed before we could download it: 33 (not in recall).

## Missed

- `centaur-sdk-py` 0.0.2 (2026-12-27): -
- `centaur-sdk-py` 0.1.2 (2026-12-27): -
- `centaur-sdk-py` 0.2.1 (2026-12-27): -
- `centaur-sdk-py` 1.0.2 (2026-12-27): -

## Unconfirmed flags

- `AutoCua` 4.2.0 (2026-12-27): remote_cmd_exec
- `acbox` 0.1.4 (2026-12-25): remote_code_exec
- `agenium-manager` 0.30.0 (2026-12-23): remote_cmd_exec
- `agenium-manager` 0.35.0 (2026-12-26): remote_cmd_exec
- `agenium-manager` 0.36.0 (2026-12-26): remote_cmd_exec
- `agenium-manager` 0.37.0 (2026-12-26): remote_cmd_exec
- `agenium-manager` 0.37.1 (2026-12-26): remote_cmd_exec
- `agenium-manager` 0.38.1 (2026-12-27): remote_cmd_exec
- `agenium-manager` 0.39.0 (2026-12-27): remote_cmd_exec
- `agenium-manager` 0.42.0 (2026-12-27): remote_cmd_exec
- `agenium-manager` 0.43.0 (2026-12-27): remote_cmd_exec
- `agenium-manager` 0.44.0 (2026-12-27): remote_cmd_exec
- `agentic-sandboxes` 0.1.0b16 (2026-12-22): exfil_cred_file
- `agentic-sandboxes` 0.1.0b17 (2026-12-22): exfil_cred_file
- `agentknit` 0.1044.0 (2026-12-26): exfil_cred_file, exfil_hostid
- `agentknit` 0.1048.0 (2026-12-26): exfil_cred_file, exfil_hostid
- `alloy-language` 1.4.1 (2026-12-27): remote_cmd_exec
- `alloy-language` 1.4.2 (2026-12-27): remote_cmd_exec
- `anton-agent` 2.26.12.21.1rc2 (2026-12-22): remote_code_exec
- `anton-agent` 2.26.12.21.1rc3 (2026-12-22): remote_code_exec
- `anton-agent` 2.26.12.21.1rc4 (2026-12-22): remote_code_exec
- `anton-agent` 2.26.12.21.1rc5 (2026-12-23): remote_code_exec
- `anton-agent` 2.26.12.21.1rc6 (2026-12-24): remote_code_exec
- `anton-agent` 2.26.12.25.1rc3 (2026-12-25): remote_code_exec
- `anton-agent` 2.26.12.25.1rc4 (2026-12-25): remote_code_exec
- `anton-agent` 2.26.12.25.1rc5 (2026-12-25): remote_code_exec
- `anyhop` 0.1.24 (2026-12-27): remote_cmd_exec
- `arctis-sound-manager` 1.7.23 (2026-12-23): remote_cmd_exec
- `arxyne` 0.21.0 (2026-12-23): exfil_cred_file
- `autoinference-utils` 0.3.7 (2026-12-25): remote_cmd_exec
- `autopwn-suite` 2.13.0 (2026-12-27): remote_cmd_exec
- `camat` 0.2.14 (2026-12-25): remote_cmd_exec
- `cf-install-services` 0.1.31 (2026-12-25): shell_download
- `chkit-py` 0.4.0 (2026-12-23): exfil_hostid
- `claude-china` 0.7.0 (2026-12-22): shell_download
- `clearcote` 0.78.0 (2026-12-22): install_beacon
- `clearml-agent` 4.0.20rc0 (2026-12-27): remote_cmd_exec
- `daecore` 0.3.11 (2026-12-24): obfuscated_payload
- `daecore` 0.3.15 (2026-12-26): obfuscated_payload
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
- `ethan-agent` 1.0.53 (2026-12-26): shell_download
- `ethan-agent` 1.0.55 (2026-12-26): shell_download
- `exomind` 0.7.3 (2026-12-23): remote_cmd_exec
- `exomind` 0.7.4 (2026-12-24): remote_cmd_exec
- `exomind` 0.7.5 (2026-12-24): remote_cmd_exec
- `fadenstack` 0.7.4.1 (2026-12-27): download_exec
