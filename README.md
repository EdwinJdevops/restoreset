# RestoreSet — offline recovery evidence

Read a frozen Paperless SQLite backup and its original files, persist the declared requirements in Relate, and inspect conflicts from a terminal or browser. Export a portable `.rl` evidence store, JSON findings and a script-free HTML report for offline review.

**Developer preview, not recovery certification.** Supported input is deliberately bounded. No cloud account, agent, model API or Node.js is needed for the terminal tool. [Working workbench](https://restoreset-workbench-edwin.shadyloom6.chatgpt.site/) · [Measured seven-case gate](experiments/paperless_gate/REPORT.md) · [Security boundaries](SECURITY.md).

## Terminal quickstart

Linux / WSL with Python 3.12 and Git. Run these commands in your shell or VS Code's terminal:

```sh
git clone https://github.com/EdwinJdevops/restoreset.git
cd restoreset
python3 -m venv .venv
.venv/bin/python -m pip install .
.venv/bin/restoreset --help
.venv/bin/restoreset demo --output demo-evidence
```

The installed command is `restoreset`. With the virtual environment activated (`source .venv/bin/activate`), the `.venv/bin/` prefix is unnecessary. The package is installed from this repository; it is not published to PyPI. Initial installation downloads the pinned Relate dependency. Demonstration and inspection are offline afterward. Linux execution was tested. WSL is the documented Windows route but was not exercised here; native Windows and macOS execution remain unverified.

`demo` creates a **synthetic conflict example**, reopening a real persisted Relate graph. It writes `evidence.rl`, `manifest.json`, `findings.json`, `report.html` and `SHA256SUMS.json` into a new directory. Open `report.html` directly in a browser; no server is needed. Import `manifest.json` into the workbench for the interactive view.

```sh
.venv/bin/restoreset inspect demo-evidence/evidence.rl
.venv/bin/restoreset inspect demo-evidence/evidence.rl --format json
.venv/bin/restoreset inspect demo-evidence/evidence.rl --format html --output inspection.html
```

The example deliberately contains a conflict, so each `inspect` command exits **1**. This is the finding, not a crash. `demo` exits 0 when example creation succeeds. Report files and evidence directories are never overwritten by these commands.

## Scan actual supported artifacts

```sh
.venv/bin/restoreset scan-paperless \
  --database /path/to/frozen/db.sqlite3 \
  --originals /path/to/frozen/media/documents/originals \
  --output recovery-evidence
```

Supply trusted, frozen, non-sensitive copies made with the application's supported backup process. This is read-only input collection; it does not make an atomic snapshot or restore the application. Supported fields follow the Paperless v2.20.15 `documents_document` schema. The adapter accepts active unencrypted documents with explicit filenames. It compares original-file bytes against Paperless's stored MD5 values and records SHA-256 input digests separately.

Budgets: **124 documents, 64 MiB per input file, 512 MiB total**. Unsupported encrypted storage, absent filenames, symlinks, traversal, special files, empty scopes and live SQLite sidecars stop collection. Native inspection accepts trusted regular `.rl` stores of at most 64 MiB. These are application budgets, not performance claims or protection against hostile database engines/filesystems.

The scanner writes the evidence store, manifest, findings, offline HTML report and output digests. Its status exits are:

| Exit | Meaning |
| --- | --- |
| 0 | Declared checks pass; or requested demo creation succeeded |
| 1 | A computed check conflicts or is unknown; suitable for a CI gate |
| 2 | Input, import, inspection or output error; no successful check is claimed |

`inspect --format json` emits `restoreset-inspection-v1`, with the root, status, source values and witness paths. Use `--root invoices` for a matching scope in a multi-application store. There are no automatic repair commands.

## Why use a graph here?

A persisted Relate store carries declared artifact relationships and supports read-only dependency witnesses without a running database service. The workbench helps inspect one requirement's source and expected/observed values while retaining original and hypothetical results separately. The terminal offers human text, JSON and offline HTML for the same inspection task.

This is a portability and investigation workflow hypothesis, **not demonstrated detection superiority**. In our seven-case Paperless experiment, the plain checker produced the same original-file classifications. Paperless's built-in checker additionally detected thumbnail and orphan-file faults outside our scope. An unfamiliar operator's improvement in investigation correctness or time remains unmeasured. Do not infer customer demand or originality from the graph display.

## Workbench development

The hosted workbench is optional. To build it locally, install Node.js 22/npm in addition to the Python prerequisites:

```sh
npm ci
npm run build
.venv/bin/python -m http.server 8000 --directory dist --bind 127.0.0.1
```

Open http://127.0.0.1:8000/ . Choose a captured case, select a requirement and inspect its source. What-if changes only observations in the model, not files or applications. Findings export preserves both versions. Manifests stay browser-local; there is no evidence-upload endpoint. Native stores are separate artifacts; the browser rebuilds its graph in memory.

## Architecture and checks

```mermaid
flowchart TD
    A["Frozen SQLite + originals"] --> B["Bounded read-only collector"]
    B --> C["Persistent Relate evidence"]
    B --> D["Manifest + input digests"]
    C --> E["Terminal / JSON / offline HTML"]
    D --> F["Browser Relate worker"]
    F --> G["Source inspector + what-if"]
```

Native engine: `relate-db==1.5.0`. Browser: `@relate/relate-wasm==1.5.0`. Original experiment entry points under `native/` remain compatibility wrappers; the installed implementation is under `python/restoreset_cli/`.

```sh
RESTORESET_PYTHON="$PWD/.venv/bin/python" bash scripts/check.sh
.venv/bin/python scripts/cli_smoke.py
```

CI builds a wheel, installs it, retains it as an Actions artifact for 14 days after successful checks, runs browser/native tests and invokes the installed console command from a temporary directory outside the checkout. It checks persisted findings, JSON/HTML output, digests, no-clobber behavior and exit codes. The workflow uses pinned action commits and read-only repository permissions. Confirm the actual Actions result for the release commit.

## Evidence and limits

- [Current validation decisions and operator comparison](docs/GATES_2026-12-11.md)
- [Contest scope and rubric audit](docs/RUBRIC_AUDIT.md)
- [External critique: every claim, sources and new experiments](docs/GEMINI_REVIEW_2026-12-10.md)
- [Exact queries and semantics](docs/QUERIES.md)
- [Seven-case protocol](experiments/paperless_gate/PROTOCOL.md) and [measured results](experiments/paperless_gate/runs/2026-12-07/results.json)
- [Directly inspectable scanner exports](examples/paperless/)
- [Validation record](docs/VALIDATION.md) and [prepared submission text](docs/SUBMISSION_DRAFT.md)

The experiment used unpatched Paperless-ngx v2.20.15 with synthetic SQLite/media state, real migrations, its rename signal, built-in checker and authenticated Django test-client routes. It did not reproduce a production crash or test PostgreSQL, OCR ingestion or a deployed HTTP server. The complete generated run is compressed in `experiments/paperless_gate/runs/2026-12-07/raw-evidence.zip`; extract it there to inspect the snapshots and logs. The separate experiment report lists full reproduction prerequisites.

The scanner excludes schema compatibility, thumbnails, archives, orphan inventory, omitted-document discovery, encryption-key availability and cold-start behavior. MD5 follows the application's existing field; it is not a collision-resistant security attestation. SHA-256 values do not authenticate the collector. [SECURITY.md](SECURITY.md) is part of the input contract.

## Contest, license and authorship

Started 5 December 2026 by Edwin Jonathan Chibuike, solo, for the **Context, connected** challenge. Recovery inspection is the application area, not a separately named track. Significant ChatGPT/Codex assistance covered research, design, implementation, testing and documentation. No earlier project source was reused. Original code is MIT; [third-party notices](THIRD_PARTY_NOTICES.md) cover Relate and the separate Paperless experiment.

Deadline: 11 December 2026 at 18:00 PST = 12 December at 03:00 WAT. [Official rules](https://relate.devpost.com/rules). No final contest submission, CNCF acceptance, patent filing, industry adoption or production-readiness claim is made.
