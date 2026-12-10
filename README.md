# RestoreSet

Inspect whether a frozen recovery bundle's declared requirements agree with its supplied artifacts. RestoreSet reads Paperless SQLite document references and original files, writes a persistent Relate graph, and opens the same observations in a browser workbench with source values, dependency witnesses and reversible what-if analysis.

**Engineering prototype.** In seven Paperless cases, our original-file detector agreed with a plain checker. Paperless's built-in checker additionally caught thumbnail and orphan-file problems outside our scope. No detection superiority, production readiness, customer adoption, global novelty or operator time saving is established. [Read the measured decision gate](experiments/paperless_gate/REPORT.md).

## Try the workbench

Prerequisites: Git, Node.js 22 with npm, Python 3.12 with venv support, and network access for the initial dependency installation. Linux is tested; macOS is intended by the script but not verified. No cloud account, model API or production credentials are needed.

```sh
git clone https://github.com/EdwinJdevops/restoreset.git
cd restoreset
bash demo.sh
```

Open http://127.0.0.1:8000/ . The script installs pinned Relate dependencies, builds the UI, runs the browser/native checks, and serves only on loopback. Ctrl-C stops it. An occupied port, absent interpreter or failed dependency install stops the script; no cloud resources are provisioned.

The first example is a mixed Paperless backup captured from the seven-case application experiment. A real rename signal changed the filename; an older database still requires the earlier path. Choose a node, inspect its expected and observed values, simulate an observation and reset it. This never repairs a file. Export findings retains original and hypothetical results separately.

Example data is synthetic. Unpatched Paperless-ngx v2.20.15 application code produced the captured SQLite/media states; the experiment used its real checker and authenticated Django test-client download/thumbnail routes. It did not test OCR, PostgreSQL, a deployed web server or a production crash.

## Scan a frozen Paperless copy

The adapter accepts the supported `documents_document` schema, active unencrypted documents with explicit filenames, a standalone SQLite backup, and the corresponding originals directory. It does not discover missing database rows or validate all Paperless functionality. It rejects unsupported inputs instead of claiming success.

After running `demo.sh` once:

```sh
.venv/bin/python native/scan_paperless.py scan \
  --database experiments/paperless_gate/runs/2026-12-07/cases/old_db_new_media/data/db.sqlite3 \
  --originals experiments/paperless_gate/runs/2026-12-07/cases/old_db_new_media/media/documents/originals \
  --output /tmp/restoreset-paperless-review
```

The public repository's raw run is compressed. Before the command above, extract `raw-evidence.zip` inside `experiments/paperless_gate/runs/2026-12-07/`. Alternatively, point the scanner at your own trusted, non-sensitive frozen copies. The output directory must not exist. Do not point it at live production state.

Outputs: `evidence.rl`, `manifest.json`, `findings.json` and `SHA256SUMS.json`. Open `manifest.json` through the workbench's **Open evidence file** control. SHA-256 values record differences under trust in the collector; they do not authenticate its publisher. Paperless's existing MD5 field is used for original-file agreement, not a security attestation.

```sh
.venv/bin/python native/scan_paperless.py inspect examples/paperless/old_db_new_media/evidence.rl
```

Exit status: `0` = scoped checks pass; `1` = contradiction or unknown; `2` = input/collection error. A conflict in the example intentionally exits `1`. Inspect reopens the persisted graph read-only. The scanner has explicit prototype budgets: 124 documents, 64 MiB per input file, 512 MiB total. Encrypted documents, absent filenames, symlinks, traversal, special files and live SQLite sidecars are unsupported. [Security boundaries](SECURITY.md).

## Architecture

```mermaid
flowchart TD
    A["Frozen SQLite + originals"] --> B["Read-only collector"]
    B --> C["Persistent Relate evidence"]
    B --> D["Manifest + input digests"]
    C --> E["Native query + witnesses"]
    D --> F["Browser Relate worker"]
    F --> G["Evidence inspector + what-if"]
```

The native path uses `relate-db==1.5.0`; browser analysis uses `@relate/relate-wasm==1.5.0`. The browser rebuilds an in-memory graph from its manifest. It does not open the binary store or hash source files. Imported manifests stay browser-local; there is no evidence-upload endpoint.

The graph shows **declared dependencies**, not automatically discovered infrastructure. Unknown observations propagate; contradictory observations take precedence. Empty/disconnected contracts and missing boolean evidence flags are rejected. [Exact queries and semantics](docs/QUERIES.md).

## Checks and evidence

```sh
RESTORESET_PYTHON="$PWD/.venv/bin/python" bash scripts/check.sh
```

The same command runs in `.github/workflows/ci.yml`: immutable action references, read-only repository permission, no cloud/model secrets, no automatic deployment. Ten browser-side tests include six engine checks that cover actual WASM/native parity across six captured examples, hypothetical preservation, unknown propagation and invalid contracts. Fourteen native tests cover the original graph checks plus scanner persistence, input preservation, corruption/missing files, traversal/symlinks, sidecars, unsupported storage and scope limits. Four additional file-import tests cover a valid manifest, malformed JSON, oversized files and invalid evidence. Counts are a checkpoint, not proof of no defects. Confirm the live Actions run before claiming remote CI passed.

- [Seven-case protocol and runner](experiments/paperless_gate/PROTOCOL.md)
- [Measured results](experiments/paperless_gate/runs/2026-12-07/results.json)
- [Directly inspectable scanner exports](examples/paperless/)
- [Critique review and rejected claims](docs/REVIEW.md)
- [Working-demo outline](docs/DEMO.md)
- [Current scope and remaining gates](SCOPE.md)

The full raw application run is under `experiments/paperless_gate/runs/2026-12-07/raw-evidence.zip` in the public repository. It contains generated snapshots, per-case logs and the original experiment stores. The seven scanner exports are directly available above without extraction. The Paperless experiment is separate from the lightweight unit suite; follow its report for full reproduction prerequisites.

## Contest and disclosure

Started 5 December 2026 by solo entrant Edwin Jonathan Chibuike for the **Context, connected** challenge. Recovery analysis is our application area, not a separately named track. ChatGPT/Codex assisted with design, implementation, research, documentation and testing. No earlier project source was reused. Paperless application source is not vendored; the separate experiment clones its pinned upstream release. Third-party engine code remains subject to its own license. See [third-party notices](THIRD_PARTY_NOTICES.md).

Deadline: 11 December 2026, 18:00 PST = 12 December, 03:00 WAT. Internal target: 11 December, 18:00 WAT. [Official rules](https://relate.devpost.com/rules). A prepared entry draft is available in `docs/SUBMISSION_DRAFT.md`; no final contest submission or industry adoption is claimed. A private Site is a review checkpoint; judge access and a final demo remain submission work.
