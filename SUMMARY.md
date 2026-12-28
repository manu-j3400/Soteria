# PyPI watch: last 14 days

Updated 2026-12-28 20:21 UTC. Releases with Python code are scanned within about an hour of upload; OSV labels arrive later, so recent days will move.

| day | releases | scanned | flagged | caught (in OSV) | unconfirmed | missed | taken down first |
Gaps (backlog skipped because the watcher fell behind): 15, most recent 2026-12-28T17:47+00:00 (23698 events, oldest 13.2 h old).

Scan delay after upload: median 181 min, 90th percentile 210 min (13509 releases measured).

|---|---|---|---|---|---|---|---|
| 2026-12-21 | 596 | 555 | 4 | 0 | 4 | 0 | 0 |
| 2026-12-22 | 2390 | 2257 | 31 | 0 | 31 | 0 | 0 |
| 2026-12-23 | 2393 | 2237 | 19 | 0 | 19 | 0 | 21 |
| 2026-12-24 | 2397 | 2252 | 13 | 0 | 13 | 0 | 2 |
| 2026-12-25 | 4212 | 3968 | 30 | 0 | 30 | 0 | 6 |
| 2026-12-26 | 3569 | 3385 | 33 | 0 | 33 | 0 | 2 |
| 2026-12-27 | 3741 | 3553 | 34 | 0 | 34 | 4 | 2 |
| 2026-12-28 | 2587 | 2446 | 24 | 0 | 24 | 0 | 0 |
| **total** | 21885 | 20653 | 188 | 0 | 188 | 4 | 33 |

- Flag rate: 0.91% of scanned releases (94 projects).
- Unconfirmed flags (false-positive candidates, not yet in OSV): 188 releases, 94 projects.
- Recall on malware we could download: 0 caught, 4 missed.
- Malware PyPI removed before we could download it: 33 (not in recall).

## Missed

- `centaur-sdk-py` 0.0.2 (2026-12-27): -
- `centaur-sdk-py` 0.1.2 (2026-12-27): -
- `centaur-sdk-py` 0.2.1 (2026-12-27): -
- `centaur-sdk-py` 1.0.2 (2026-12-27): -

## Unconfirmed flags

- `AutoCua` 4.2.0 (2026-12-27): remote_cmd_exec
- `CASSIA` 1.4.3 (2026-12-28): exfil_hostid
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
- `agenium-manager` 0.46.1 (2026-12-27): remote_cmd_exec
- `agenium-manager` 0.48.2 (2026-12-28): remote_cmd_exec
- `agenium-manager` 0.48.3 (2026-12-28): remote_cmd_exec
- `agentic-sandboxes` 0.1.0b16 (2026-12-22): exfil_cred_file
- `agentic-sandboxes` 0.1.0b17 (2026-12-22): exfil_cred_file
- `agentic-sandboxes` 0.1.0b19 (2026-12-27): exfil_cred_file
- `agentknit` 0.1044.0 (2026-12-26): exfil_cred_file, exfil_hostid
- `agentknit` 0.1048.0 (2026-12-26): exfil_cred_file, exfil_hostid
- `agentknit` 0.1049.0 (2026-12-27): exfil_cred_file, exfil_hostid
- `agentknit` 0.1053.0 (2026-12-28): exfil_cred_file, exfil_hostid
- `agentknit` 0.1054.0 (2026-12-28): exfil_cred_file, exfil_hostid
- `agentknit` 0.1055.0 (2026-12-28): exfil_cred_file, exfil_hostid
- `agentknit` 0.1056.0 (2026-12-28): exfil_cred_file, exfil_hostid
- `agentknit` 0.1057.0 (2026-12-28): exfil_cred_file, exfil_hostid
- `agentknit` 0.1058.0 (2026-12-28): exfil_cred_file, exfil_hostid
- `agentknit` 0.1059.0 (2026-12-28): exfil_cred_file, exfil_hostid
- `alloy-language` 1.4.1 (2026-12-27): remote_cmd_exec
- `alloy-language` 1.4.2 (2026-12-27): remote_cmd_exec
- `alloy-language` 1.5.0 (2026-12-27): remote_cmd_exec
- `alloy-language` 1.6.0 (2026-12-27): remote_cmd_exec
- `amd-gaia` 0.28.3rc5 (2026-12-28): exfil_env_bulk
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
- `code-coordinator` 0.5.987 (2026-12-28): exfil_env_bulk, exfil_hostid, remote_cmd_exec
- `daecore` 0.3.11 (2026-12-24): obfuscated_payload
- `daecore` 0.3.15 (2026-12-26): obfuscated_payload
- `desktop-monkey` 0.25.1 (2026-12-28): remote_cmd_exec
- `dinary` 1.15.0 (2026-12-23): shell_download
- `dinary` 1.15.1 (2026-12-24): shell_download
- `dinary` 1.15.2 (2026-12-24): shell_download
