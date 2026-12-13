# Paperless export-folder compatibility

The [capture](capture/results.json) runs unmodified Paperless-ngx v2.20.15 commit `05e48b23166df7c7afe6f329b460b0511a89496c` against the synthetic SQLite snapshot from the [application experiment](../paperless_gate/runs/2026-12-07/). Its actual `document_exporter` produces both flat and `--use-folder-prefix` layouts. Each has two document records among 227 exported records.

`scan-export` is then executed on each layout unchanged, with one original missing, and with one original changed: six adapter cases, expected exits `0`, `1`, and `1` per layout. Before/after hashes check that inspection preserves supplied files. Native tests also reopen the graph and reject unsupported versions, split manifests, unsafe paths, duplicate IDs, encrypted storage and output inside the export ([tests](../../native/test_export.py)).

## Reproduce the upstream export

Use Linux/Python 3.12, the installed RestoreSet source checkout, uv, and the system prerequisites required by Paperless. The exporter environment is separate from the RestoreSet environment:

```sh
git clone --branch v2.20.15 --depth 1 https://github.com/paperless-ngx/paperless-ngx.git ../paperless-upstream
(cd ../paperless-upstream && uv sync --frozen --no-dev --no-default-groups)
.venv/bin/python experiments/export_compatibility/run.py --upstream ../paperless-upstream --app-python ../paperless-upstream/.venv/bin/python --restoreset .venv/bin/restoreset --output /tmp/restoreset-export-compatibility
```

The output directory must be new. `run.py` creates each export target directory before invoking Paperless, preserves the virtual-environment interpreter path, captures argv/exits/stdout/stderr, and refuses a modified or different upstream commit.

That first capture uses synthetic SQLite application output. The [subsequent backend run](backends-2026-12-13/results.json) adds actual PostgreSQL 16.11 execution and Paperless v3.6.0; it does not establish raw-database dump compatibility, MariaDB, OCR ingestion, production documents, split exports or ZIP exports.

## SQLite and PostgreSQL exports

[`run_backends.py`](run_backends.py) pins v2.20.15 to `05e48b23166df7c7afe6f329b460b0511a89496c` and v3.6.0 to `a678ab4ad0b1806044dbde9bab0c51f6ac9f8ad0`. It seeds four synthetic text documents through each version's Django models in a fresh SQLite database and in a temporary PostgreSQL database. It exports both layouts without modifying upstream tracked files, then runs `scan-export`, `inspect` and `locate` on matching, missing, flipped and truncated copies: eight exports, 32 cases.

The [seed records and command output](backends-2026-12-13/) include the actual database backend/version and each document checksum. Version 2.20.15 exports MD5 and `storage_type`; version 3.6.0 exports SHA-256 without `storage_type`. [Native tests](../../native/test_export_backends.py) check the two digest contracts, copy selection, encrypted-metadata rejection and certificate tampering. PostgreSQL listens only on a selected loopback port with a random SCRAM password; the harness stops its server in `finally` and uploads no documents.

With the two pinned source checkouts and their `.venv` environments installed using `uv sync --frozen --no-dev --no-default-groups`, the executed command is:

```sh
.venv/bin/python experiments/export_compatibility/run_backends.py --source-v2 .tools/paperless-v2 --source-v3 .tools/paperless-v3 --postgres-bin .tools/postgres/bin --restoreset .venv/bin/restoreset --output backend-exports
.venv/bin/python experiments/export_compatibility/check_backends.py --directory backend-exports
```

The harness requires PostgreSQL server binaries and `psycopg[binary]` in each application's environment; the [CI job](../../.github/workflows/ci.yml) installs exact driver versions and executes all eight exporters. The [capture replay](check_backends.py) verifies checked-in export hashes, raw inspection witness paths and selected-copy digests without requiring a database server.

## Check captures without installing Paperless

```sh
.venv/bin/python experiments/export_compatibility/check_capture.py
.venv/bin/python -m unittest native.test_export -v
```

These commands check captured artifacts and the adapter; they do not rerun Paperless. The [source-checkout guide](../../docs/COMPATIBILITY.md) shows the eight-command interface and native profiles.
