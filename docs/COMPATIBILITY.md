# Source-checkout export inspection and native profiles

`scan-export` and `--profile large` are source-checkout additions. The published v0.1.1 wheel and tag remain unchanged; that wheel has seven commands and does not contain these additions. Install this repository's current source for the commands below:

```sh
git clone https://github.com/EdwinJdevops/restoreset.git
cd restoreset
python3 -m venv .venv
.venv/bin/python -m pip install .
.venv/bin/restoreset scan-export --export experiments/export_compatibility/capture/prefixed --output export-evidence
.venv/bin/restoreset inspect export-evidence/evidence.rl
```

Both commands exit `0` for the two matching originals in the captured v2.20.15 export. Evidence output directories must be outside frozen input directories. `scan-export` uses `metadata.json:version`, `documents.document` records, `__exported_file_name__`, and `fields.checksum` from a non-split export. Other application metadata is not imported into the evidence graph; original contents are read to compute digests ([adapter](../python/restoreset_cli/exporter.py), [actual exporter runs](../experiments/export_compatibility/capture/results.json)).

The [backend experiment](../experiments/export_compatibility/backends-2026-12-13/results.json) runs unmodified v2.20.15 and v3.6.0 exporters against SQLite and PostgreSQL 16.11: eight flat/folder-prefixed exports and 32 matching/missing/flipped/truncated cases, with four synthetic documents per export. `inspect` reopens each graph and checks all four witness paths; `locate` finds a checksum-matching copy for each injected failure without changing the inputs ([replay](../experiments/export_compatibility/check_backends.py)).

Version 2.20.15 requires a 32-character MD5 and `storage_type=unencrypted`; version 3.6.0 requires a 64-character SHA-256 and no legacy `storage_type` field. Unknown versions, additional/encrypted metadata, and version/digest mismatches exit `2` without evidence output ([tests](../native/test_export_backends.py)). Raw PostgreSQL/MariaDB dumps and other export versions remain unsupported. Archive and thumbnail references are not validated. An export's unreferenced assets are not classified as orphan originals, because metadata, thumbnails, archives and originals can share a directory. Missing files produce conflicts without diagnosing why they are missing.

## Native profiles

| Limit | `standard` default | `large` opt-in |
|---|---:|---:|
| Active documents | 124 | 1024 |
| Enumerated files | 256 | 2048 |
| Directory entries | 512 | 4096 |
| Metadata reference rows | 4096 | 16384 |
| Bytes per file | 64 MiB | 64 MiB |
| Input read budget | 512 MiB | 512 MiB |
| Evidence manifest JSON | 1 MiB | 16 MiB |

`scan-paperless` and `scan-export` accept `--profile large`. The manifest stores the profile; `locate` applies its file/entry limits automatically and retains the shared 512 MiB backup-read budget. `inspect` can reopen the large graph; certificate verification accepts certificate JSON up to 16 MiB. Native graph validation rejects more than 1028 nodes, 2048 edges, 16 path edges or 20000 traversal visits ([implementation](../python/restoreset_cli/inventory.py), [graph validation](../python/restoreset_cli/core.py), [cross-check](../python/restoreset_cli/evidence.py)).

The browser stays at 128 nodes, 256 edges and 1 MiB manifests; large native manifests are not supported by that UI. No graph or document set is silently truncated.

## Measured size, not a production-throughput claim

The [native run](../experiments/scale/runs/2026-12-12/results.json) scans 124, 512 and 1024 synthetic documents on one Linux host, reopens every document witness, locates candidates for all three injected failures, and compares input hashes before and after. Each size has one measurement; the files are short generated text, not a production document corpus. Elapsed times and process peak RSS are observations for that run, not comparative or universal performance figures.

```sh
.venv/bin/python experiments/scale/run.py --output /tmp/restoreset-native-scale --sizes 124 512 1024
.venv/bin/python -m unittest native.test_scale -v
```

The tests reject 1025 documents without emitting partial evidence, preserve the 124-document default, and sign/verify a certificate containing all 1024 document checks. Relate import now uses one node batch and one edge batch; the existing classification and witness tests still apply. No speedup over the previous importer is claimed.

The [124-document byte run](../experiments/scale/runs/2026-12-13-byte-scale/results.json) uses 1 MiB originals; the [1024-document byte run](../experiments/scale/runs/2026-12-13-count-bytes/results.json) uses 64 KiB originals. Both preserve input hashes, inspect every document witness and locate all three injected failures; stdout/stderr are retained beside each result. These files are generated text, with three deliberately missing/changed inputs, not production documents. The [byte-limit tests](../native/test_byte_budgets.py) accept a 64 MiB file, reject 64 MiB + 1 byte before evidence output, and check the shared inventory-read budget.

```sh
.venv/bin/python experiments/scale/run.py --output /tmp/restoreset-byte-scale --sizes 124 --bytes-per-document 1048576
.venv/bin/python experiments/scale/run.py --output /tmp/restoreset-count-bytes --sizes 1024 --bytes-per-document 65536
```

## Operator evidence

The [operator protocol](../experiments/operator_trial/README.md) now uses the actual `scan-paperless` → persisted graph → `locate` workflow. Both conditions expose database references, observations, witnesses and the supplied backup inventory; the linked condition additionally displays the product's computed candidate joins. Automated controls compare those joins with the generated answer key, retain wrong-answer/false-approval controls, and are labelled automated. Independent operator correctness or time benefit remains unmeasured.

The [automated recovery drill](../experiments/recovery_drill/README.md) tests whether printed candidates can supply a staged recovery. It repairs the three failing synthetic originals to 12/12 checks, then ingests six public NIST PDFs through Paperless v3.6.0, breaks three originals, imports a repaired export and verifies six source-matching HTTP downloads after restarting the application process. Both tools detect the three faults. The [raw outcome](../experiments/recovery_drill/runs/2026-12-13/results.json) retains four negative controls, including a coherent export restoring only 5/6 targets despite passing reference checks. The 301-page public corpus has published reuse terms; it is not customer production data.
