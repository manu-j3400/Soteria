# Changelog

All notable changes to Soteria are documented here. The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project
adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Detection
- `backend/eval_pypi/release_diff.py`: compares a PyPI release with the one before
  it and flags code that newly runs on install or import (network, process, dynamic
  code, encoded payloads, new dataflow findings), for catching hijacked releases
  of established projects. Parses only; nothing is installed or executed. No false
  alarms on the latest release of 42 popular packages (Dec 2026).
- `backend/eval_pypi/n8n_node_audit.py`: audits n8n community node packages on npm
  for credential theft: nodes that read credentials and send to hosts the package
  never declares, request-capture services, process spawning, code that reaches
  into n8n's encryption key or credential store, install hooks, and JS dataflow
  findings. Tarballs are read in memory, never installed. A run over 1,498
  packages flagged 38 for human review; most have ordinary explanations (CLI
  bridges, a vendor's second domain), which is why flags are leads, not verdicts.

## [2.3.2] - 2026-12-17

### Detection
- Second held-out day (3,055 unseen PyPI releases): v5.3.1 flagged 1.12% of
  projects; after narrowing four rules, 0.96%. Most remaining flags really download
  and run code. Datadog recall unchanged (73.6%, 0 lost).
- Corrected the 2.3.1 held-out figure: 10 projects (0.44%), not 8; the earlier
  count came from a review script that read files the scanner skips.

## [2.3.1] - 2026-12-16

### Detection
- First held-out test: every PyPI upload of one day (2,881 releases), never seen
  while tuning. v5.3 flagged 0.79% of projects as malicious (v4: 1.49%); after
  fixing the shapes behind those flags, 0.35%. Datadog recall unchanged (73.6%,
  0 lost). See RESULTS.md "Held-out live run".
- Reverse shells need a socket descriptor; appended and `*`-spliced argument lists
  are resolved; `session.get("key")` is a dict; blocklists of service names and
  RFC 2606 hosts (`example.invalid`) are not destinations; the whole environment
  reaching a helper only through a parameter is a weak signal.

## [2.3.0] - 2026-12-16

### Detection
- Credential files zipped and uploaded, `exec` of marshal / decrypt chains carried
  in the code, public-obfuscator output, multi-line hidden commands.
- Datadog malware corpus: 70.4% -> 73.6% strong, 0 lost; 0 new strong projects on
  the 968 PyPI-week projects these rules can touch (RESULTS.md v5.3).

### Scanner
- Findings a malicious-behavior finding already explains are not listed again;
  summaries list each line once; stale Kyber labels removed.

## [2.2.0] - 2026-12-15

### Detection
- Import aliases resolved; raw-socket sends, browser-cookie / DPAPI stealers and
  encrypted (Fernet) payloads detected; host info sent from module-level code is
  an import-time beacon; setup scripts recognized under any filename.
- Datadog malware corpus: 64.3% -> 70.4% strong, 0 lost; 0 new strong projects on
  the 1,795 PyPI-week projects these changes can touch (RESULTS.md v5.2).

## [2.1.0] - 2026-12-14

### Detection
- New `backend/src/detector.py`: hidden payloads (base64 / hex / zlib / reversed,
  nested) are decoded and analyzed; escaped `eval` chains, request-catcher
  beacons, install-time fingerprinting, hidden shell commands and commands
  assembled in variables are detected. Static only.
- Datadog malware corpus: strong detection 46.4% -> 64.0%, 0 lost; 0 new strong
  flags on the PyPI-week releases the new rules could touch (see RESULTS.md v5).
- Precision: command rules only fire when network data decides what runs; single
  environment values, login credentials and metadata-service queries are no
  longer treated as exfiltration. Benign PyPI-week projects with a strong flag:
  79 -> 35, with no malware lost (RESULTS.md v5.1).

## [2.0.0] - 2026-12-14

Focus release: Soteria is a dataflow-first Python malware detector.

### Changed
- The malware verdict comes from package-level dataflow rules (source to sink),
  measured on real PyPI uploads. Pattern hits are issues to review and never
  make code malicious. ML and GCN scores are advisory metadata.
- Website sign-ins (Supabase, including Google) are accepted by the API.
- Rate limits key on the real client IP behind Render's proxy.
- Frontend is split into per-page chunks (~3x less to download on first visit).

### Removed
- Research engines (DeceptiNet, SymbAPT, RLShield, MemShield, ContainerGuard,
  AgentShield, Ruflo) and the sales automation scripts. Kept on the
  `experimental` branch.
- The SNN temporal profiler, which executed submitted code.
- ~675 auto-synced Semgrep fragments that were matched as plain substrings.
- Model Lab, knowledge-graph and gamification UI.

## [1.0.0] - 2026-06-22

First stable release. Soteria is a production multi-engine code security platform.

### Detection
- Six-layer detection pipeline: pattern scan, entropy profiler, SNN temporal
  profiler, Random Forest ensemble, GCN inference, and optional Semgrep.
- 1,498 vulnerability patterns across 13 languages via tree-sitter.
- 101-feature Random Forest ensemble (89 AST node counts + 12 engineered features).
- Graph Convolutional Network over control-flow graphs with adaptive blending
  (activates at validation F1 ≥ 0.60).
- Structural normalization that defeats variable-renaming obfuscation.

### Platform
- Production Flask middleware: JWT auth, SQLite scan history, per-user rate
  limiting, 24h result caching, webhook notifications.
- Online retraining pipeline with persistent retrain log.
- KL-divergence model-drift detection with auto-retrain scheduler.
- GitHub OAuth (PKCE), CSV/PDF export, OpenAPI/Swagger docs.

### Security Engines
- **Kyber** — multi-modal deep program analysis (TDA, Siamese GCN, SNN).
- **DeceptiNet** — hypergame-theoretic DRL honeypot orchestrator.
- **SymbAPT** — neurosymbolic APT hunter with MITRE ATT&CK rules.
- **RLShield** — multi-agent MAPPO SOC response orchestrator.
- **AgentShield** — DOM Merkle-hash TOCTOU detector (Rust).
- **ContainerGuard** — container-escape detection via syscall-graph GNN.
- **MemShield** — ROP-chain and heap-spray memory-exploit detection.
- **Ruflo** — MCP server exposing the scanning API to AI agents.

### Infrastructure
- React 18 + Vite 6 frontend on Vercel, Flask API on Render, Docker support.
- CI: middleware tests, mypy type-checking, Kyber PR taint analysis.
- 154 passing tests.

[1.0.0]: https://github.com/manu-j3400/Soteria/releases/tag/v1.0.0
