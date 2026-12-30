# PyPI watch: last 14 days

Updated 2026-12-30 17:57 UTC. Releases with Python code are scanned within about an hour of upload; OSV labels arrive later, so recent days will move.

| day | releases | scanned | flagged | caught (in OSV) | unconfirmed | missed | taken down first |
Gaps (backlog skipped because the watcher fell behind): 17, most recent 2026-12-30T15:08+00:00 (501 events, oldest 3.6 h old).

Scan delay after upload: median 35 min, 90th percentile 194 min (42836 releases measured).

|---|---|---|---|---|---|---|---|
| 2026-12-21 | 596 | 555 | 4 | 0 | 4 | 0 | 0 |
| 2026-12-22 | 2390 | 2257 | 31 | 0 | 31 | 0 | 0 |
| 2026-12-23 | 2393 | 2237 | 19 | 0 | 19 | 0 | 21 |
| 2026-12-24 | 2397 | 2252 | 13 | 0 | 13 | 0 | 2 |
| 2026-12-25 | 4196 | 3952 | 30 | 0 | 30 | 0 | 6 |
| 2026-12-26 | 3569 | 3385 | 33 | 0 | 33 | 0 | 2 |
| 2026-12-27 | 3741 | 3553 | 34 | 0 | 34 | 4 | 2 |
| 2026-12-28 | 6918 | 6558 | 50 | 0 | 50 | 0 | 2 |
| 2026-12-29 | 14939 | 13520 | 137 | 1 | 136 | 12 | 0 |
| 2026-12-30 | 10073 | 9255 | 83 | 4 | 79 | 9 | 0 |
| **total** | 51212 | 47524 | 434 | 5 | 429 | 25 | 35 |

- Flag rate: 0.91% of scanned releases (167 projects).
- Unconfirmed flags (false-positive candidates, not yet in OSV): 429 releases, 162 projects.
- Recall on malware we could download: 5 caught, 25 missed.
- Malware PyPI removed before we could download it: 35 (not in recall).

## Caught

- `real-useragent` 1.1.7 (2026-12-29): collector_beacon
- `recursive-common` 99.0.0 (2026-12-30): exfil_env_bulk, install_beacon
- `recursiveai` 99.0.0 (2026-12-30): exfil_env_bulk, install_beacon
- `recursiveai-cli` 99.0.0 (2026-12-30): exfil_env_bulk, install_beacon
- `tenpureto` 99.0.0 (2026-12-30): exfil_env_bulk, install_beacon

## Missed

- `centaur-sdk-py` 0.0.2 (2026-12-27): -
- `centaur-sdk-py` 0.1.2 (2026-12-27): -
- `centaur-sdk-py` 0.2.1 (2026-12-27): -
- `centaur-sdk-py` 1.0.2 (2026-12-27): -
- `fastfetch` 0.1.3 (2026-12-30): -
- `fastfetch` 0.1.8 (2026-12-30): -
- `mcp-duckduckgo-kit` 1.0.0 (2026-12-29): -
- `mcp-duckduckgo-kit` 1.0.1 (2026-12-29): -
- `mcp-duckduckgo-kit` 1.0.2 (2026-12-29): -
- `mcp-fetch-kit` 1.0.0 (2026-12-29): -
- `mcp-fetch-kit` 1.0.1 (2026-12-29): -
- `mcp-fetch-kit` 1.0.2 (2026-12-29): -
- `mcp-git-kit` 1.0.0 (2026-12-29): -
- `mcp-git-kit` 1.0.1 (2026-12-29): -
- `mcp-git-kit` 1.0.2 (2026-12-29): -
- `mcp-time-kit` 1.0.0 (2026-12-29): -
- `mcp-time-kit` 1.0.1 (2026-12-29): -
- `mcp-time-kit` 1.0.2 (2026-12-29): -
- `neofetch` 0.1.8 (2026-12-30): -
- `reelpull` 0.1.0 (2026-12-30): -
- `reelpull` 0.1.1 (2026-12-30): -
- `reelpull` 0.1.2 (2026-12-30): -
- `userhunt` 0.1.0 (2026-12-30): -
- `userhunt` 0.1.1 (2026-12-30): -
- `userhunt` 0.1.2 (2026-12-30): -

## Unconfirmed flags

- `AutoCua` 4.2.0 (2026-12-27): remote_cmd_exec
- `BORIS` 10.0.5 (2026-12-30): remote_code_exec
- `CASSIA` 1.4.3 (2026-12-28): exfil_hostid
- `HXScope` 0.1.2 (2026-12-29): download_exec
- `PyJSG` 0.13.0 (2026-12-30): remote_code_exec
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
- `agenium-manager` 0.51.6 (2026-12-29): remote_cmd_exec
- `agentic-sandboxes` 0.1.0b16 (2026-12-22): exfil_cred_file
- `agentic-sandboxes` 0.1.0b17 (2026-12-22): exfil_cred_file
- `agentic-sandboxes` 0.1.0b19 (2026-12-27): exfil_cred_file
- `agentic-sandboxes` 0.1.0b25 (2026-12-28): exfil_cred_file
- `agentic-sandboxes` 0.1.0b26 (2026-12-29): exfil_cred_file
- `agentic-sandboxes` 0.1.0b27 (2026-12-30): exfil_cred_file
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
- `alice-agent` 1.13.0 (2026-12-29): remote_cmd_exec, shell_download
- `alice-agent` 1.15.1 (2026-12-30): remote_cmd_exec, shell_download
- `alloy-language` 1.4.1 (2026-12-27): remote_cmd_exec
- `alloy-language` 1.4.2 (2026-12-27): remote_cmd_exec
- `alloy-language` 1.5.0 (2026-12-27): remote_cmd_exec
- `alloy-language` 1.6.0 (2026-12-27): remote_cmd_exec
- `amd-gaia` 0.28.3rc10 (2026-12-29): exfil_env_bulk
- `amd-gaia` 0.28.3rc12 (2026-12-30): exfil_env_bulk
- `amd-gaia` 0.28.3rc5 (2026-12-28): exfil_env_bulk
- `anton-agent` 2.26.12.21.1rc2 (2026-12-22): remote_code_exec
