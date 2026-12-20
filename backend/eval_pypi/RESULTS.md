# Soteria on one week of PyPI

Scope: Soteria is a multi-language detector (tree-sitter parsing plus the
vulnerability_db pattern set for Go, Rust and others). This evaluation covers
only the Python path: the AST model, constant categories and the Python
dataflow rules. Nothing here measures the other language paths.

First run, Oct 17. Hand labels are a first pass and still need human review.
Rerun `crosscheck.py` + `precision.py` around Oct 21 to 22: takedown reports
lag publishes, so more true positives will show up.

## Data

| | releases |
|---|---|
| Releases in the week (changelog) | 74,441 (13,174 from new projects, 61,267 updates) |
| Fetched: all new-project releases + random 3,000 updates | 16,174 |
| Scored (.py files present) | 15,203 (11.2M functions, median 196 per release) |
| Gone before download | 373, of which 46 are known malware |
| Known malware among scored | 2 (`pyyi` 2.4.1, 2.4.2; MAL-2026-17866, removed from PyPI Oct 17) |

Ground truth: OSV `MAL-*` / malicious-package advisories (includes
ossf/malicious-packages), Datadog malicious-packages manifest, PyPI removal.
Update rows are reweighted x20.4 to the full week.

## Models

| model | training data | features | held-out mal. F1 | held-out FPR (per function) |
|---|---|---|---|---|
| baseline (`acidModel.pkl`) | 5,780 original samples | 101 AST | 0.81 (reported) | 2.1% (reported) |
| realdata | + 26.5k real PyPI benign units (Sep 24 to 26) + 8.9k Datadog malware units | 101 AST | 0.863 | 5.1% |
| constcat | same rows | 101 AST + 20 constant categories | 0.872 | 4.6% |

Held-out split is grouped by package. Datadog recall for the retrained models
is not reported because ~85% of those packages were in their training set.

## Results on the week

| model / rule | functions flagged | releases flagged (week) | precision | 95% CI upper | Datadog recall |
|---|---|---|---|---|---|
| baseline, any unit >= 0.5 | 34.9% | 99.2% | 0.003% | 2.5% | 68% |
| baseline, install-time unit | | 84.6% | 0.003% | 2.5% | 49% |
| realdata, any | 2.8% | 91.8% | 0.003% | 2.9% | n/a |
| realdata, install-time | | 47.5% | 0 of 6,376 | 5.4% | n/a |
| constcat, any | 2.5% | 90.3% | 0.003% | 3.0% | n/a |
| constcat, install-time | | 45.5% | 0 of 5,905 | 6.1% | n/a |
| risky constant category alone (no model) | | 8.5% | 0 of 1,037 | 2.5% | 35% |
| baseline + risky constant, same unit | | 2.6% | 0 of 262 | 2.5% | 11% |

0 malicious found in 682 hand-reviewed flagged releases. The only known
malware still downloadable (`pyyi`) ranks around the median under every model
(top 30 to 60%), so no threshold catches it without flagging a third of PyPI.

## Why

1. **Training shortcut.** `Import` nodes appear in 76% of malicious training
   samples and 7% of benign. Benign = CodeSearchNet functions, malicious =
   mostly CyberNative DPO (LLM-written *vulnerable* code, not malware). The
   baseline learned "has imports / looks like a module" = malicious.
2. **Wrong unit.** Even at 2.5% per function, a 196-function release has
   1 - 0.975^196 ≈ 99% chance of at least one flag. Scoring has to be
   per package, not max-over-functions.
3. **Constants help, a little.** Same rows, constant categories add +0.009 F1
   and -0.5pt FPR. They don't fix the unit problem.
4. **pyyi miss.** Decode (`gzip.decompress(b64decode(...))`, cli.py:678) and
   `exec(compile(...))` (cli.py:681) are separate statements; server URL comes
   from `PY2_SERVER` env var with fallback to an unknown domain. Needs
   dataflow (source -> decode -> exec), not a single-expression check.

## False-positive patterns (first-pass labels)

Baseline, any-unit sample (n=150): import-only modules 31%, ordinary functions
28%, test files 27%, other module-level code 9%.

Baseline + risky constant, same unit (n=150): Telegram/Discord/Slack bot code
42%, SDKs reading `*_API_KEY` and calling their own API 29%, tunnel/paste host
mentions in docs/tests 11%, public-IP lookups (ipify etc.) 8%.

Risky constants alone (n=150): API-key SDKs 40%, bot code 23%, hardcoded
backend IPs 9%, test fixtures 9%, IP lookups 7%.

Feross's patterns, seen but rare in samples:
- binary fetchers: `pulsecheckcli` (shoutrrr from GitHub releases),
  `chatify-app` (downloads Ollama)
- install-time network: `camb` setup.py runs `git clone`
- security tooling: `adxpl-forge` (AD red-team kit) and `ttprism` (attack
  test corpus) were quarantined by Norton after download
- licensing obfuscation: none in samples. Bundled/vendored: 3 releases.

## Package-level dataflow rules (Oct 19)

`backend/src/dataflow_rules.py`: def-use taint over the AST, per package.
Sources: network responses, whole-environment dumps, host identity,
credential files, decoders. Sinks: exec/eval, subprocess/os.system, network
sends, plus constant shell downloaders and reverse shells. No model.

| version | rule | week flagged | precision | Datadog recall (raw / unique payloads) |
|---|---|---|---|---|
| v2 (bug-fixed, untuned) | strong | 3.5% | 0.08% (pyyi caught) | 39.6% / 23% |
| v2 | install-time only | 0.1% (9) | 0 of 9 | 39.9% / 21% |
| v3 (tuned on this week) | strong | 1.7% | 0.17% (pyyi caught) | 35.3% / 17% |
| v3 | install-time only | 0.05% (7) | 0 of 7 | 37.8% / 18% |

0 malicious among 240 hand-read dataflow-flagged releases. v3 was tuned on
these labels, so its week numbers are optimistic; the live-collector week
(Oct 19 to 23) is the held-out test. v2 outputs are in `scores/dataflow_v2/`.

Dataflow false positives (v2 sample, n=240): dev tools running subprocesses
57, LAN-IP lookups 54, test code 33, device registration/telemetry 30,
installers and self-updaters (curl | sh, download wheel then pip install) 29,
import-hook mocks 22. `webrunc` execs code from a caller-supplied URL: a
dangerous API by design, not malware.

### Live held-out run (collected Oct 19 to 20, v3 rules frozen before collection)

1,593 releases (all 1,038 new projects, 638 of 11,336 updates), downloaded
within minutes of publish. Reweighted to the full window (11,453 releases).

| rule | flagged (raw) | malicious | precision (reweighted) | 95% CI |
|---|---|---|---|---|
| model, any unit | 1,574 (99.4%) | 2 | 0.02% | to 2.5% |
| dataflow strong | 20 (2.1%) | 2 | 5.7% (raw 2/20 = 10%) | 1.4% to 25% |
| dataflow any | 26 (3.0%) | 2 | 4.3% (raw 7.7%) | 1.0% to 20% |
| dataflow install-time | 2 (0.2%) | 1 | | |

v4 (parameter taint, built and frozen on Datadog + the eval week, never on
this data): any-rule flags 32, malicious 3. It catches `vinted-mocked-apis`
(the beacon-through-a-parameter miss) and adds 5 benign flags (cluster
registration, device session, a ClamAV GUI's issue report, an offensive
security tool's OSINT lookup, an endpoint health check). `memories-core` and
`hx-depconf-canary` still missed.

True positives: `asurion` 99.0.0 (dependency-confusion PoC, MAL-2026-18045,
flagged install-time) and `pyyi` 2.5.0, a re-upload of the pyyi payload
(`run_payload`: base64+gzip from a space-z.ai server, then exec) after
PyPI removed 2.4.x. Not in OSV/Datadog at scan time; still live on PyPI
Oct 19. Reported to PyPI via "Report project as malware" on Oct 20
with an Inspector link to the exec line (cli.py:659). Missed: `vinted-mocked-apis` and `memories-core` (dependency-confusion
beacons passing the hostname through a function parameter, which the rules
don't track). New false-positive shapes seen but not tuned on: NSS `certutil`,
`start cmd.exe /k`, `os.dup` of stdout read as a reverse shell.

What no .py rule can see (subagent read of missed Datadog clusters, not
counted exactly): metadata-only typosquats, droppers that only declare a
stealer in install_requires, payloads in .so/.bat/.dll/.sh/.js files.
Estimated 100 to 150 of 758 unique payload clusters.

### v4: parameter-aware taint (Oct 19, not yet adopted)

`backend/src/dataflow_rules_v4.py` (`dataflow_scan.py --rules v4`, output in
`scores/dataflow_v4/`). v3 is unchanged and stays the rule set for the live run.
When a call passes labeled values into a package function (same resolution
as return values: unique, non-generic name, `f()` or `self.f()`; plus bare calls
to a generic name defined at the top of the same module, marked `loose`), the
callee is re-analyzed with those parameters labeled (memoized per label set,
depth 2). Findings sit on the callee's line, with the caller in `via`, and count as
install-time when the outermost caller is. Only exfil-source labels (env dump,
cred file, hostinfo/hostid) cross into parameters. Pushing NET/NETFILE/DECODED down too
(`scores/dataflow_v4_alllabels/`) found nothing extra on Datadog but took week
strong flags from 143 to 350. Those were all dev tools and self-updaters passing response
fields to their own subprocess helpers.

| rule | v3 | v4 | v4, all labels |
|---|---|---|---|
| Datadog strong, raw / unique payloads | 35.3% / 16.8% (127) | 39.8% / 19.0% (144) | same as v4 |
| Datadog install-time, raw / unique | 37.8% / 18.2% (138) | 40.8% / 18.9% (143) | 40.8% / 19.0% |
| week strong (raw, of 15,203) | 143 (0.94%) | 153 (1.01%) | 350 (2.30%) |
| week any | 217 | 254 | 452 |
| week install-time | 7 | 9 | 12 |

Most of the Datadog gain is one Discord-token-stealer family (cred file read,
then posted by an upload helper: 74 releases, 9 clusters), plus `send(data)`-style
env/hostname beacons. Of the 47 week releases newly flagged by v4 (37 any + 10
strong), all were read and none is malicious: generic HTTP wrappers handed
labeled config (lonoboard, pdt-cli, omnimarket, scriptcollection, semantic-memory-mcp),
device login/registration (hexiel, ergoda, hopsworks, aisquare-cli, stimulir,
protolabs-agent), telemetry/report posts (autoclip-mcp, adbc-replicate,
jcodemunch-mcp), localhost health probes (aicortex*, conexus), IP geolocation
(archivebox), token refresh (aden-hive), API lookups (depictio-cli), LLM call
(wfpy), self-update download (lium.io). Both new install-time flags are files that
happen to be named `setup.py` (a CLI's `setup` command, a build helper). Decide
on adoption after the live run, by rescanning it with `--rules v4`.

## npm, one day (Oct 19, JS dataflow rules)

`backend/src/dataflow_rules_js.py` (tree-sitter port of the same rules, plus
npm install hooks) and `npm_scan.py`. `fetch_npm.py` sampled 2,000 of 5,462
new packages and 1,000 of 43,595 updated ones from the replicate.npmjs.com
changes feed; 2,610 downloaded (5 more were already npm security-holding
placeholders). Unweighted counts below.

| rule | flagged | malicious | precision |
|---|---|---|---|
| JS code dataflow rules | 28 (1.1%) | 0 | 0% |
| `url_dependency` (metadata) | 6 (0.23%) | 6 | 6 of 6 |

- All 3 OSV-known malicious packages in the sample were missed by the code
  rules: dependency-only droppers with a 35-byte index.js whose payload is a
  dependency on an http(s) tarball (`ltidisafe` from
  `ltidi.storage.googleapis.com/depenconf/`, version 99.9.1). The
  `url_dependency` rule was written after seeing them, so its 6/6 is
  optimistic. It found 3 more packages from the same campaign that were not
  in OSV yet: `@jm-telefonica/multibrand-components`,
  `@fmr-ap153177/apex-kit-icons`, `@factoryz/apollo`.
- The 28 code flags are bundler output: Ajv validators compiled with
  `new Function` (12), legit script loaders (p5, a 3D engine), and whole
  programs in one chunk where `process.env` and `fetch` end up in the same
  scope. Feross's point 3 exactly: bundlers rewrite structure. Minified files
  were already skipped; bundled-but-readable `dist/` code is the open problem.

## Caveats

- Backfill, not live: malware removed before download (46 known) is missing,
  so true positives are undercounted. `fetch_pypi.py live` fixes this.
- Constant-category gate rules were tuned on 28 smoke-test packages from
  inside the eval window.
- Labels are one reviewer's first pass, heuristic patterns plus manual review
  of risky and install-time units. Blind second pass (Oct 20): an independent
  AI reviewer relabeled 25 random dataflow-flagged releases (week + live)
  without seeing the first labels. Agreement 20/20 on the items with code
  (19 direct, wandb-hivemind resolved: token exchange with W&B's own
  hivemind.wandb.tools); 5 items had no snippet (v2 flags that v3 no longer
  emits) and were excluded. No human second reviewer yet.
- Datadog samples are mostly GuardDog detections (selection bias).

## Reproduce

```bash
cd backend/eval_pypi
python3 -I fetch_pypi.py backfill --days 7 --update-sample 3000 --out ~/soteria_pypi_eval
python3 -I ingest_datadog.py --out ~/soteria_malware_samples --before 2026-10-01
python3 -I fetch_pypi.py backfill --days 2 --lag-hours 504 --new-sample 1000 \
    --update-sample 1000 --seed 7 --out ~/soteria_pypi_train_benign
python3 -I train_variants.py
python3 -I score.py --data ~/soteria_pypi_eval --tag baseline
python3 -I score.py --data ~/soteria_pypi_eval --tag constcat --model ../ML_master/acidModel_constcat.pkl
python3 -I crosscheck.py --data ~/soteria_pypi_eval --tag baseline
python3 -I label_sheet.py --data ~/soteria_pypi_eval --tag baseline --n 150
python3 -I precision.py --data ~/soteria_pypi_eval --tag baseline
```

`report.sh <data_dir> [tags...]` runs the scoring half in one go: score.py
(default tag `baseline`; other tags use `ML_master/acidModel_<tag>.pkl`),
dataflow_scan.py, crosscheck.py `--refresh-osv`, live_strata.py when needed,
label_sheet.py, precision.py. `SKIP_SCORE=1` reuses existing scores.
label_sheet.py keeps labels already filled in.

When `scores/dataflow/packages.csv` exists, precision.py and label_sheet.py
add dataflow rules: `df_any` (any rule fires), `df_strong` (any except
`decoded_exec` / `exfil_hostinfo`), `df_install` (finding in install-time
code), `model_and_df` (any unit >= 0.5 and `df_any`). Datadog recall uses the
malware dir's dataflow scan, so run `dataflow_scan.py --data
~/soteria_malware_samples` first.

Live collection (keeps malware that's taken down within days):

```bash
python3 -I fetch_pypi.py live --hours 168 --update-rate 0.06 --out ~/soteria_pypi_live
./report.sh ~/soteria_pypi_live
```

A live dir has no strata.json from the fetcher; live_strata.py builds it from
releases_all.jsonl (deduped) and the manifest on every report.sh run. Update
weights use the actual fetched share, which runs slightly above
`--update-rate` because releases re-seen in a later poll get another draw.

Nothing from PyPI or the malware set is installed, imported or executed. Only
`.py` text is kept; Datadog samples stay in their encrypted zips and stored code
snippets are zlib+base64 encoded so antivirus doesn't delete result files.

## v5: evasion handling (Dec 14, 2026)

`backend/src/detector.py` = v4 rules plus what a read of the v4 misses in the
Datadog corpus called for. All static: payloads are decoded and parsed, never run.
This is what the scanner (`/analyze`, `/batch-scan`) uses.

- **Hidden payloads.** String/bytes constants that are code, or decode to it
  (base64, urlsafe, hex, zlib/gzip/bz2/lzma, reversed strings, nested up to 3
  levels), are analyzed as extra modules. `obfuscated_payload` when such a
  payload is exec'd and does more than computation.
- **`builtin_obfuscation`**: `eval("\x65\166\x61\x6c")`-style rebuilding of builtins.
- **`collector_beacon`**: a request-catcher / OAST host (webhook.site, interactsh,
  oast.*, pipedream, Burp Collaborator, canarytokens, dnslog ...), possibly
  base64-encoded, that reaches a network call (directly, through a variable, or
  a loop over a list of URLs).
- **`install_beacon`**: `exfil_hostinfo` in install-time code (a `setup.py` that
  calls `setup()`, build hooks, a top-level `__init__.py`).
- **`decoded_cmd_exec`**: a shell command decoded from an encoded constant and run.
- **`shell_download`** also checks command strings built in variables; certutil
  only in download/decode modes; well-known official installers (claude.ai,
  astral.sh, get.docker.com, sh.rustup.rs ...) are not downloaders.
- v4 opt-ins (`opts=`, `urlopen_get_hostid=`) keep the frozen v3/v4 numbers above reproducible.

### Datadog corpus (2,467 packages; 2,416 with parseable .py after skipping tests)

| | strong |
|---|---|
| v4 (as shipped in 2.0) | 1,122 (46.4%) |
| v5 | **1,546 (64.0%)** |

424 newly caught, 0 lost. Sole new rule responsible: collector_beacon 148,
obfuscated_payload 85, builtin_obfuscation 60, shell_download 54,
install_beacon 35, decoded_cmd_exec 16, several 15, others 11. Unique payload
shapes (name-agnostic hash of the most suspicious file): 127 of the 483 shapes v4
missed are now caught. 135 missed packages carry no code-level signal at all
(metadata-only typosquats, stealers declared in `install_requires`, binaries).

**Optimistic:** the rules were designed by reading these misses, so this is not a
held-out number. The next live collector run is the test.

### PyPI week (false positives)

6,322 of the 15,203 releases contain a string the new rules key on (decoders,
collector hosts, `powershell`/`certutil`/`/dev/tcp`, `gethostname`/`getuser`,
`eval("`); the rest cannot gain a v5 finding. Those 6,322 were scanned (matching
files only, tests skipped) with v4 and v5 side by side.

First pass: 26 new strong releases from 9 projects, all benign. Shapes: ordinary
`bytes.decode()` output passed to subprocess, a CLI subcommand file named
`setup.py`, `curl | bash` of an official installer, `certutil -addstore` for a CA,
`__import__("builtins").open`, and security tools listing webhook.site in test
data or prompts. The rules were tightened for each (above). **After: 0 new strong
releases.** Also tuned on this data, so optimistic; scanning matching files only
can miss cross-file context, and the late reversed-base64 change was not
re-scanned over all 6,322 (it only decodes padding-first strings).

Reproduce: `backend/eval_pypi/corpus_scan.py` (zips or package dirs, v4 vs v5
side by side, `--cands` / `--only-matching` for the false-positive pass).

## v5.1: precision (Dec 14, 2026)

The PyPI-week releases v4 flags strong are all labeled benign (124 hand-labeled,
29 unlabeled). Reading them showed the strong rules firing on shapes that never
decide what runs or what leaves the machine. New opt-ins in
`dataflow_rules_v4.py`, used by the detector:

- **`cmd_position`**: `remote_cmd_exec` / `download_exec` only when network data
  decides *what runs*: the command string, the program, the script an
  interpreter runs (also when the interpreter is a variable), or code after
  `-c` / `-Command`. Not when it is a later argument (`pip install pkg==<ver>`,
  `tar -xf <downloaded archive>`, `curl -o <file> <url>`). Program variables
  (`curl = shutil.which("curl")`) and `cmd + [...]` are resolved.
- **`env_item`**: `env["X"]` / `env.get("X")` is one setting, not the whole environment.
- **`hostid_auth`**: `auth=` / `headers=` / `timeout=` are not what a request sends
  (a username sent as a login is not a beacon).
- `shell_download`: querying the cloud metadata service is not a download, but
  only when it is the sole host (Datadog has setup.py hooks that read a GCP
  token from metadata.google.internal and POST it to webhook.site).

All of these only remove findings, so they cannot add false positives.

| | week strong releases (170 releases of the 87 projects v4 flags) | Datadog strong (2,406) |
|---|---|---|
| v5 | 144 releases, 79 projects | 1,546 |
| **v5.1** | **68 releases, 35 projects** | **1,546** (0 lost) |

Left on purpose: packages that download a binary or installer and run it
(updaters, VLC / CLI bootstrap), `exec(response.text)` tools (webrunc), and
`pyyi` (the live malware). Still noisy: `exfil_env_bulk` when code iterates
`os.environ.items()` to build configuration (8 projects).

## v5.2: second recall pass (Dec 15, 2026)

Read the Datadog packages v5.1 still missed (860, 362 shapes). Additions:

- **Import aliases** (`from os import system as _ssystem`, `import urllib.request
  as urqt`) are resolved before analysis, on a copy of the tree.
- **`socket_vars`**: `.send()` on any variable bound to `socket.socket()` /
  `create_connection()` is a network send (system info over a raw socket).
- **`stealer_sources`**: `browser_cookie3.*`, `CryptUnprotectData`, and credential
  files copied or archived (zip before upload) are credential sources.
- **Encrypted payloads**: `exec` of anything `.decrypt()`-ed is
  `obfuscated_payload`; with the Fernet key in the code the payload is decrypted
  and analyzed.
- **Import-time fingerprinting anywhere**: host info sent from module-level
  code runs on import. 0 of 15,203 PyPI-week releases do that (v4 findings), so
  it is `install_beacon`. A file that imports setuptools / distutils and calls
  `setup()` is install-time under any name.

| Datadog (2,406 with parseable .py, tests skipped) | strong |
|---|---|
| v4 | 1,122 (46.6%) |
| v5.1 | 1,546 (64.3%) |
| **v5.2** | **1,694 (70.4%)**, 0 lost vs v5.1 or v4 |

Newly caught by sole new rule: install_beacon 71, shell_download 53 (aliased
`os.system` downloaders), exfil_cred_file 13, several 10, other 1.

**PyPI week:** 1,795 of 8,076 projects (3,981 releases) contain a string these
changes can act on (aliased network/process/encoding imports, raw sockets,
cookie/DPAPI calls, `.decrypt(`, host-info calls). Scanned (matching files only,
tests skipped): 7 strong releases, all in projects already flagged by v4; **0 new
projects.** The setup-script-under-any-name change came after that scan and was
checked on Datadog only. Same caveat as v5: built on these misses, tuned on this week.

## v5.3: third recall pass (Dec 16, 2026)

- **Archive exfiltration**: credential files (wallets, browser profiles, `~/.ssh`
  ...) written into a ZipFile / tarfile whose path, or a file opened from it,
  reaches a network call -> `exfil_cred_file` (Exodus-wallet stealers zip
  `seed.seco` / `passphrase.json` and upload the zip to a Telegram bot).
- **Unpacking chains**: `exec` of something `marshal.loads`-ed or `.decrypt()`-ed
  through any chain of variables in the same scope -> `obfuscated_payload`, only
  when the blob is carried in the code (a constant or a decoder over one).
  `marshal.loads(<bytes read from a file>)` + `exec` is import machinery
  (`zipimport`) and stays quiet; a vendored stdlib on the PyPI week caught this.
- **Obfuscator signatures**: output of public obfuscators PyPI malware favors
  (pyobfuscate.com, BlankOBF, Hyperion, Kramer-Specter) that executes what it
  rebuilt. PyArmor is not included (vendors use it).
- Decoded shell commands may span lines (`type nul > x.txt\ndir`).

| Datadog (2,406) | strong |
|---|---|
| v5.2 | 1,694 (70.4%) |
| **v5.3** | **1,772 (73.6%)**, 0 lost |

Newly caught by sole new rule: obfuscated_payload 56, exfil_cred_file 20,
decoded_cmd_exec 2.

**PyPI week:** 968 projects (2,168 releases) contain `marshal`, `.decrypt(`, an
obfuscator marker, or an archive API next to a credential path. Scanned: one new
project family (a vendored CPython stdlib, zipimport) flagged; the rule was
tightened (blob must be carried in the code, chains are scope-aware) and it no
longer is. **0 new strong projects.** Same caveat: built on these misses.

## Held-out live run (Dec 16, 2026)

Every rule so far was tuned on the Datadog corpus and the October PyPI week, so
neither measures how the detector behaves on code it has never seen. This run
does: every PyPI release uploaded in the 24 hours before Dec 16 (backfill from
the PyPI changelog, 3,015 releases), plus three hours collected live as uploads
happened. Static parsing only; nothing was installed or run.

**Data.** 2,881 backfill releases downloaded (2,288 projects; 2,830 contain
Python, 45 timed out or failed to parse, `litellm` among them). 13 were already
removed as malware before download (`port-thread`, `pyhrev99`-`pyhrev102`, all
in OSV's malicious-packages list), so the backfill holds no known malware.
Cross-checking every downloaded name against OSV finds `litellm` and `plural`,
but OSV lists other versions (1.82.7/1.82.8/1.107.0 and 0.0.1) than the ones we got
(1.108.32 and 0.44.0). The live collector got 134 releases, none in OSV.

**False-positive rate (strong verdicts, i.e. "malicious").**

| | releases | projects |
|---|---|---|
| v4 | 49 (1.73%) | 34 (1.49%) |
| v5.3 (as deployed) | 23 (0.81%) | 18 (0.79%) |
| v5.3 + this pass (v5.3.1) | 12 (0.42%) | 10 (0.44%) |

Live-collected releases: v4 2 strong, v5.3 + this pass 0.

**What the 18 v5.3 flags were, and what changed.**

- *Fixed (8 projects):* `os.dup2(log.fileno(), 1)` read as a reverse shell
  (the descriptor must now come from a socket); `[cli] + args` and
  `[*command, wheel]` read as a downloaded script in the script slot (appended
  lists are spliced, flags are skipped); `session.get("model")` read as an HTTP
  GET (a requests session takes a URL, not a bare key); a guardrail's blocklist
  of service names (`"webhook.site"` among 15 others) read as a collector
  beacon; test fixtures and scanner rules running `curl http://example.invalid/...
  | sh` (RFC 2606 hosts never resolve to an attacker); `os.environ` reaching
  an LLM or HTTP helper only through a function parameter (now a weak signal,
  `exfil_env_via_param`).
- *True behavior, benign intent (5):* a CLI that pipes a GitHub-hosted install
  script to bash, one that downloads a PowerShell installer and runs it with
  `-Command`, a device-registration call that sends the hostname and machine id
  to the vendor, and two builds of a cloud-VM bootstrap script that downloads
  and runs a launcher (see the correction below). These do exactly what droppers and beacons do; the verdict is
  "this code downloads and runs a script" and a human decides whether the host
  is trusted.
- *Residual imprecision (5):* a version string from PyPI's JSON API ending up in
  an install command, flow-insensitive taint where one variable name holds
  network data in one branch and a command argument in another, and a detached
  background launcher misread as a shell download.

**Recall held.** Datadog strong stays at 1,772 / 2,406 (73.6%), 0 lost. The one
rule that can add findings (splicing `*name` lists) was checked on the 1,571
PyPI-week projects with a `[*name, ...]` literal near a process call: no new
strong projects. 7 new regression samples (4 benign, 3 malicious) cover these
shapes. Same caveat as before, now smaller: the fixes were made after looking
at this day's flags, so the 0.35% is a tuned number on this day; the 0.79% for
v5.3 is the honest held-out one.

**Correction (Dec 17).** The "after" row above first said 9 releases / 8
projects. Those counts came from a review script that read every file,
including tests and files over 1 MB, which the scanner skips. Re-run with the
scanner itself, v5.3.1 flags 12 releases / 10 projects on this day:
`freesolo-flash` and `freesolo-flash-dev` were not fixed. They ship a cloud-VM
bootstrap script that downloads `launch.py`, checks its SHA-256 and runs it,
which is exactly what the rule describes. The review script now loads files
the same way the scanner does.

## Second held-out day (Dec 17, 2026)

The Dec 16 fixes were made after looking at that day's flags, so its "after"
number is tuned. This is the next day, scored with v5.3.1 as deployed before
anyone looked at it: every PyPI upload from Dec 16 to Dec 17 that was not already
in the Dec 16 run. That leaves 3,055 releases (2,994 with Python) from 2,490
projects, 2,231 of them never seen in any earlier run. The known malware
uploaded in this window (`pyhrev99` to `pyhrev102`, in OSV) was taken down
before download. `litellm` 1.112.8 / 1.115.0rc1 and `plural` 0.44.2 share names
with OSV entries, but OSV lists other versions of them.

| strong ("malicious") | releases | projects |
|---|---|---|
| v5.3.1, held out | 50 (1.67%) | 28 (1.12%) |
| after this pass | 34 (1.14%) | 24 (0.96%) |

| Dec 16 set, scored by the scanner | releases | projects |
|---|---|---|
| v5.3.1 | 12 (0.42%) | 10 (0.44%) |
| after this pass | 11 (0.39%) | 9 (0.39%) |

v5.3 scored 0.79% of projects on its held-out day and v5.3.1 scores 1.12% on
this one. The day-to-day spread is larger than the gain from one round of
fixes, so one day is not enough to state a stable false-positive rate. Several
days are needed before quoting one.

**What the 24 remaining flags are.**

- *Download and run code (14):* installers and self-updaters that fetch a binary
  or script and execute it (Ollama, GNSS tools, SVG tools, a CLI's own
  binary), a CLI that pipes a GitHub script to bash, cloud-VM bootstrap scripts
  that download and run a launcher, and a Blender add-on whose update check
  executes the source it downloads. This is the behavior the rules describe;
  the verdict can't know the host is the vendor's.
- *Send machine or browser data to their own service (2):* device registration
  with hostname and machine id, and a CLI that reads browser cookies and posts
  them to its own API.
- *Security-tool fixture (1):* a scanner's positive-test sample that downloads
  and runs a binary.
- *Imprecision (7):* flow-insensitive taint (the environment copied into one
  variable, a network response into a same-named one elsewhere), an LLM client
  path where env-derived settings reach the request, a notebook kernel's own
  `exec` of cells it receives, and a CI script's version strings in install
  steps.

**Fixed in this pass (4 projects; all changes narrow a rule):**

- `start x.exe` must be a command (first word, after `cmd /c`, or after a
  separator). `-m app start --port 8788 ... pythonw.exe` is not. The first
  version of this change lost 61 Datadog packages (`start
  {python.replace('.exe','w.exe')}`, executables under `Start Menu\Programs`),
  which the Datadog check caught; both shapes are now explicit and tested.
- Plain code in a string whose only hosts are reserved (`collector.invalid`,
  `evil.invalid`) is test data. Security tools ship fake attack scripts.
- `sess.logs.get(page)` is a dict on an attribute, and a Chrome DevTools
  `session.send("Page.captureScreenshot", ...)` sends nothing off the machine.

Datadog strong stays 1,772 / 2,406, 0 lost. 10 new regression samples.
