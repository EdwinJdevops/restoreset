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

The checked-in files are synthetic application output. No PostgreSQL server, raw PostgreSQL dump, MariaDB server, OCR ingestion, production corpus, split export, ZIP export, or different Paperless version was tested. The export-format adapter does not establish raw-database compatibility.

## Check captures without installing Paperless

```sh
.venv/bin/python experiments/export_compatibility/check_capture.py
.venv/bin/python -m unittest native.test_export -v
```

These commands check captured artifacts and the adapter; they do not rerun Paperless. The [source-checkout guide](../../docs/COMPATIBILITY.md) shows the eight-command interface and native profiles.
