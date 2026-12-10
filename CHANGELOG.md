# Changelog

All notable changes to Soteria are documented here. The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project
adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Detection
- `backend/eval_pypi/llm_scan.py` and `llm_compare.py`: score each release with an LLM
  behind any OpenAI-compatible endpoint (built for Cisco's Foundation-Sec-8B-Instruct)
  on the same dataset as the rules, and list where the LLM and the dataflow rules
  disagree. `precision.py` reports `llm`, `llm_and_df` and `llm_or_df` alongside the
  existing rules, plus tokens and cost per release. Not yet run on the real week.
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
