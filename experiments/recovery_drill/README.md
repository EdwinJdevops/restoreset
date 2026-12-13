# From a copy plan to a restarted application

The [recorded drill](runs/2026-12-13/results.json) repairs three synthetic originals in private staging, changing the result from 9/12 to 12/12 matching references. Its second workload ingests six published NIST PDFs through unmodified Paperless v3.6.0: 301 pages and 9,077,273 original bytes. Three originals are then deleted, flipped or truncated. RestoreSet selects three matching copies from an older backup while rejecting a newer corrupt backup, and the experiment copies those candidates into a new staged export.

Paperless's `document_importer` restores the staged export into a fresh SQLite application state and rebuilds its search index. After the importer exits, a separate WSGI process starts on a random loopback port. Six token-authenticated HTTP downloads match the source SHA-256 digests ([response records](runs/2026-12-13/http-downloads.json), [server log](runs/2026-12-13/http-server.stderr.txt)). Restored extracted-text digests match the ingestion records; six thumbnail responses return HTTP `200` through Django's authenticated test client ([ingestion](runs/2026-12-13/corpus-ingest.json), [import](runs/2026-12-13/corpus-import.json)).

## Compared with the current Paperless checker

Paperless v3.6.0's own checker detects the same three original-file faults ([command output](runs/2026-12-13/paperless-sanity-cli.stdout.txt), [structured diagnostics](runs/2026-12-13/paperless-sanity.json)). Its captured command exits `0` while printing three document errors; RestoreSet's broken-set scan exits `1`. Detection superiority is not established.

RestoreSet's CLI runs in a new virtual environment without Django ([installation provenance](runs/2026-12-13/installed-module.stdout.txt)). Its [copy plan](runs/2026-12-13/corpus-locate.stdout.txt) joins each failing document to a supplied backup path and observed SHA-256. That plan supplies the three staged replacements used in the fresh import. The experiment does not compare human investigation time.

## Negative controls

| Change | Reference / plan result | Recovery outcome |
|---|---|---|
| Apply only one candidate in a separate staging directory | Two conflicts remain | Complete recovery is not reported |
| Remove the sole matching copy of one original | `not_found`; preflight refuses the plan | Zero staging writes |
| Remove one document record and its original from a coherent export | Five remaining references pass | Fresh import recovers 5/6 independently listed targets |
| Remove one thumbnail while retaining all original references | Original-file checks pass | The application thumbnail requirement fails |

The [replay](check.py) checks the four controls, witness paths, candidate digests, HTTP responses, baseline diagnostics and runner hashes against stored output. The [copy-preflight tests](../../native/test_recovery_drill.py) cover missing candidates, changed content, wrong roots, traversal, symlinks and duplicate/incomplete document sets.

## Reproduce

The [CI job](../../.github/workflows/ci.yml) installs Python 3.12, the pinned v3.6.0 application environment with `uv sync --frozen --no-dev --no-default-groups`, Ghostscript, Poppler, Tesseract and libmagic. With that source checkout at `.tools/paperless-v3` and RestoreSet installed as described in [Contributing](../../docs/CONTRIBUTING.md):

```sh
.venv/bin/python -m pip wheel --no-deps . --wheel-dir .tools/drill-wheel
.venv/bin/python experiments/recovery_drill/download.py --output .tools/nist-corpus
.venv/bin/python experiments/recovery_drill/run.py --upstream .tools/paperless-v3 --wheel .tools/drill-wheel/restoreset_evidence-0.1.1-py3-none-any.whl --corpus .tools/nist-corpus --output recovery-results
.venv/bin/python experiments/recovery_drill/check.py --directory recovery-results
```

The runner installs the supplied wheel outside the checkout. Paperless ingestion uses its actual synchronous `consume_file.run` task with OCR disabled, no archive generation, and in-memory task/channel transports. The restarted HTTP process listens only on `127.0.0.1`; its random token is sent on stdin and omitted from captures. RestoreSet prints a read-only plan; the experiment explicitly performs the staged copies. No worker fleet, public network deployment or failover is tested.

## Corpus and interpretation

The six [corpus records](corpus.json) identify NIST FIPS 180-4, 197-upd1, 202, 203, 204 and 205 with URLs, byte sizes, SHA-256 digests and attribution. NIST publishes [reuse terms for its technical publications](https://www.nist.gov/open/copyright-fair-use-and-licensing-statements-srd-data-software-and-technical-series-publications); the downloader writes the six citations and terms URL to `NOTICE.txt` and rejects changed source bytes. Original PDFs and mutated copies are not committed.

The recorded outcomes cover the 12-document synthetic set and six-publication application workload. They contain no independent operator session, customer production backup, human time-saving measurement or evidence of customer demand. The omitted-document and thumbnail controls retain two cases where passing original-reference checks do not satisfy the full recovery target.
