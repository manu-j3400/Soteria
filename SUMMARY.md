# PyPI watch: last 14 days

Updated 2026-12-29 17:33 UTC. Releases with Python code are scanned within about an hour of upload; OSV labels arrive later, so recent days will move.

| day | releases | scanned | flagged | caught (in OSV) | unconfirmed | missed | taken down first |
Gaps (backlog skipped because the watcher fell behind): 16, most recent 2026-12-28T20:31+00:00 (5062 events, oldest 5.1 h old).

Scan delay after upload: median 149 min, 90th percentile 200 min (28430 releases measured).

|---|---|---|---|---|---|---|---|
| 2026-12-21 | 596 | 555 | 4 | 0 | 4 | 0 | 0 |
| 2026-12-22 | 2390 | 2257 | 31 | 0 | 31 | 0 | 0 |
| 2026-12-23 | 2393 | 2237 | 19 | 0 | 19 | 0 | 21 |
| 2026-12-24 | 2397 | 2252 | 13 | 0 | 13 | 0 | 2 |
| 2026-12-25 | 4212 | 3968 | 30 | 0 | 30 | 0 | 6 |
| 2026-12-26 | 3569 | 3385 | 33 | 0 | 33 | 0 | 2 |
| 2026-12-27 | 3741 | 3553 | 34 | 0 | 34 | 4 | 2 |
| 2026-12-28 | 6918 | 6558 | 50 | 0 | 50 | 0 | 2 |
| 2026-12-29 | 10590 | 9571 | 105 | 0 | 105 | 0 | 0 |
| **total** | 36806 | 34336 | 319 | 0 | 319 | 4 | 35 |

- Flag rate: 0.93% of scanned releases (128 projects).
- Unconfirmed flags (false-positive candidates, not yet in OSV): 319 releases, 128 projects.
- Recall on malware we could download: 0 caught, 4 missed.
- Malware PyPI removed before we could download it: 35 (not in recall).

## Missed

- `centaur-sdk-py` 0.0.2 (2026-12-27): -
- `centaur-sdk-py` 0.1.2 (2026-12-27): -
- `centaur-sdk-py` 0.2.1 (2026-12-27): -
- `centaur-sdk-py` 1.0.2 (2026-12-27): -

## Unconfirmed flags

- `AutoCua` 4.2.0 (2026-12-27): remote_cmd_exec
- `CASSIA` 1.4.3 (2026-12-28): exfil_hostid
- `Pyhoot` 1.4.3 (2026-12-29): remote_code_exec
- `academia-dl` 0.0.2 (2026-12-28): remote_cmd_exec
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
- `agenium-manager` 0.50.0 (2026-12-28): remote_cmd_exec
- `agenium-manager` 0.50.1 (2026-12-28): remote_cmd_exec
- `agenium-manager` 0.51.0 (2026-12-28): remote_cmd_exec
- `agenium-manager` 0.51.1 (2026-12-29): remote_cmd_exec
- `agenium-manager` 0.51.2 (2026-12-29): remote_cmd_exec
- `agenium-manager` 0.51.3 (2026-12-29): remote_cmd_exec
- `agenium-manager` 0.51.4 (2026-12-29): remote_cmd_exec
- `agenium-manager` 0.51.5 (2026-12-29): remote_cmd_exec
- `agentic-sandboxes` 0.1.0b16 (2026-12-22): exfil_cred_file
- `agentic-sandboxes` 0.1.0b17 (2026-12-22): exfil_cred_file
- `agentic-sandboxes` 0.1.0b19 (2026-12-27): exfil_cred_file
- `agentic-sandboxes` 0.1.0b25 (2026-12-28): exfil_cred_file
- `agentic-sandboxes` 0.1.0b26 (2026-12-29): exfil_cred_file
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
- `agentknit` 0.1068.0 (2026-12-29): exfil_cred_file, exfil_hostid
- `agentknit` 0.1069.0 (2026-12-29): exfil_cred_file, exfil_hostid
- `agentknit` 0.1070.0 (2026-12-29): exfil_cred_file, exfil_hostid
- `agentknit` 0.1071.0 (2026-12-29): exfil_cred_file, exfil_hostid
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
- `anton-agent` 2.26.12.29.1rc1 (2026-12-29): remote_code_exec
- `anton-agent` 2.26.12.29.1rc2 (2026-12-29): remote_code_exec
