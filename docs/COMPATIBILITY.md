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

Both commands exit `0` for the two matching originals in the captured export. Evidence output directories must be outside frozen input directories. `scan-export` uses `metadata.json:version`, `documents.document` records, `__exported_file_name__`, and `fields.checksum` from a non-split export. Other application metadata is not imported into the evidence graph; original contents are read to compute digests ([adapter](../python/restoreset_cli/exporter.py), [actual exporter runs](../experiments/export_compatibility/capture/results.json)).

Flat and folder-prefixed v2.20.15 exports are tested. Archive and thumbnail references are not validated. An export's unreferenced assets are not classified as orphan originals, because its metadata, thumbnails, archives and originals can share a directory. Missing files produce conflicts without diagnosing why they are missing.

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

## Operator evidence

The [operator protocol](../experiments/operator_trial/README.md) now uses the actual `scan-paperless` → persisted graph → `locate` workflow. Both conditions expose database references, observations, witnesses and the supplied backup inventory; the linked condition additionally displays the product's computed candidate joins. Automated controls compare those joins with the generated answer key, retain wrong-answer/false-approval controls, and are labelled automated. Independent operator correctness or time benefit remains unmeasured.
