# RestoreSet
RestoreSet helps Paperless-ngx operators inspect backup references, find checksum-matching copies and sign evidence using Relate.
[![CI](https://github.com/EdwinJdevops/restoreset/actions/workflows/ci.yml/badge.svg)](https://github.com/EdwinJdevops/restoreset/actions/workflows/ci.yml) [![Release v0.1.1](docs/assets/release-v0.1.1.svg)](https://github.com/EdwinJdevops/restoreset/releases/tag/v0.1.1)

## Quickstart
Prerequisites: Python 3.12 on Linux; WSL execution has not been tested; OpenSSH is required for signing.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install https://github.com/EdwinJdevops/restoreset/releases/download/v0.1.1/restoreset_evidence-0.1.1-py3-none-any.whl
.venv/bin/restoreset demo --output evidence > demo.txt
.venv/bin/restoreset inspect evidence/evidence.rl > inspection.txt
head -n 5 inspection.txt
```

`inspect` exits `1` for the sample's three failing documents; `head` prints these exact lines ([capture](docs/evidence/docs-v0.1.1/quickstart.stdout.txt)):

<!-- restoreset:demo:start -->
```text
RestoreSet | offline recovery evidence
Scope: 12 checks, stored MD5 vs actual file, read-only.
Result: CONFLICT
12 documents | 9 match | 3 fail
Failure classes: missing, byte-flipped, truncated
```
<!-- restoreset:demo:end -->

[Live workbench](https://restoreset-workbench-edwin.shadyloom6.chatgpt.site/) · [CLI reference](docs/COMMANDS.md) · [Architecture tutorial](docs/guides/reference-consistency.md)

![12-document workbench](docs/assets/workbench-1280.png)

## Recorded application result
In the **seven-case application experiment**, the independent newer recovery target was documents `1` and `2`; `old_db_old_media` served the expected bytes for document `1`, while document `2`, added after that snapshot, returned HTTP `404`.
That snapshot passed its stored-reference checks and recovered one of its one stored originals, but only **one of the two newer-target originals** ([raw states, downloads and target](experiments/paperless_gate/runs/2026-12-07/results.json)).

The [recovery drill](experiments/recovery_drill/README.md) ingests six published NIST PDFs (301 pages), breaks three originals, applies three matching-copy records to a staged export and verifies six source-matching HTTP downloads after a fresh Paperless import and fresh HTTP process startup. Paperless v3.6.0's checker also detects all three faults; the drill retains partial-repair, missing-copy, omitted-target and thumbnail failures.

## How it works
```mermaid
flowchart TD
  A["Frozen SQLite + originals"] --> B["collector"]
  B --> C["Relate evidence.rl graph"]
  B --> M["manifest.json"]
  C --> T["inspect / locate / certify"]
  M --> T
  M --> W["Browser WebAssembly workbench"]
```

The [collector](python/restoreset_cli/collector.py) reads Paperless rows and original-file digests into `Artifact` nodes and `REQUIRES` edges.
`inspect` reopens `evidence.rl`; `locate` and `certify` also cross-check `manifest.json` against the graph ([implementation](python/restoreset_cli/evidence.py)).
The browser runs the [same Cypher traversal](docs/QUERIES.md) in Relate WebAssembly and displays supplied matching-copy records ([native/browser tests](tests/engine.test.mjs), [display code](src/app.mjs)).

## Commands
The table describes the source checkout; `scan-export` and `--profile large` are absent from the released v0.1.1 wheel ([source installation, captures and profiles](docs/COMPATIBILITY.md)).

Flags below are checked against [source-checkout help](docs/evidence/backend-scale-2026-12-13/source-help.json); `2` means input, dependency or verification error.

| Command | Purpose | Key flags / arguments | Exit codes |
|---|---|---|---|
| `demo` | Write 12-document SQLite/files and evidence | `--output` | `0` created; `2` error |
| `scan-paperless` | Read database references and original files | `--database`, `--originals`, `--output`, `--profile` | `0` match; `1` conflict; `2` error |
| `scan-export` | Inspect a frozen v2.20.15 or v3.6.0 export folder | `--export`, `--output`, `--profile` | `0` match; `1` conflict; `2` error |
| `inspect` | Query a persisted graph | `store`, `--root`, `--format`, `--output` | `0` match; `1` conflict/unknown; `2` error |
| `locate` | Print latest supplied checksum-matching copies | `--evidence`, `--backups`, `--format` | `0` candidates/no failures; `1` missing/ambiguous; `2` error |
| `certify` | Sign evidence and link a preceding certificate | `--evidence`, `--key`, `--identity`, `--allowed-signers`, `--output`, `--previous` | `0` signed; `2` error |
| `verify-cert` | Verify signature, evidence hashes and graph result | `certificate`, `--evidence`, `--allowed-signers` | `0` verified; `2` error |
| `verify-ledger` | Verify ordered certificates against an external head | `certificates`, `--allowed-signers`, `--expected-head` | `0` verified; `2` error |

## Measured against existing tools
The **eight-case tool comparison** adds an unreferenced original to the seven application cases; [raw exit codes, logs and setup](docs/MEASUREMENTS.md) retain the original v0.1.0 captures.
“Caught” means a fault was reported, including advisory orphan output; “clean” means no fault was reported for that tool's checks.

<!-- restoreset:comparison:start -->
| Case | RestoreSet | Paperless sanity checker | `sha256sum -c` | `restic check --read-data` |
|---|---|---|---|---|
| Old DB + old media | Clean references | Clean | Hashes match | Repository intact |
| Old DB + new media | Caught missing reference | Caught missing reference | Not designed for cross-file references | Repository intact |
| New DB + old media | Caught missing originals | Caught missing originals/thumbnail | Not designed for cross-file references | Repository intact |
| New DB + new media | Clean references | Clean | Hashes match | Repository intact |
| Old DB + retained old paths | Caught unreferenced originals | Caught unreferenced files | Not designed for unlisted files | Repository intact |
| Corrupt original | Caught wrong digest | Caught wrong digest | Caught changed bytes | Repository intact |
| Missing thumbnail | Missed thumbnail | Caught missing thumbnail | Caught missing file | Repository intact |
| Extra unreferenced original | Caught orphan, advisory | Caught orphan, warning | Not designed for unlisted files | Repository intact |
<!-- restoreset:comparison:end -->

`restic check` measured **repository integrity only** after each case was backed up; these results do not score it as an application-consistency miss.
Paperless's checker also flags both path-mismatch cases and catches the thumbnail RestoreSet misses; its command exits `0` even when its log reports errors ([raw logs](experiments/comparison/runs/v0.1.0/)).
Inspection names the database row in `checks[].source` and the dependency path in `checks[].witness`; `locate` adds document-linked matching copies in `plan[].selected` ([JSON captures](docs/AGENT.md#json-field-contract)), without establishing superior fault detection.

## Scope
**Covered:** Paperless v2.20.15 SQLite active unencrypted originals with explicit filenames; source-only flat/folder-prefixed non-split v2.20.15/MD5 and v3.6.0/SHA-256 exports from SQLite/PostgreSQL ([32 cases](experiments/export_compatibility/backends-2026-12-13/results.json)); orphan inventory for SQLite, read-only copy plans and signed evidence; standard/large profiles: 124/1024 active rows, 4096/16384 references, 256/2048 files, 512/4096 entries, depth 16, 64 MiB/file, 512 MiB total, 1–16 backup roots; browser 1 MiB manifests, 128 nodes, 256 edges, 16 roots, 2048 visits and a 15-second timeout ([limits](docs/ARCHITECTURE.md#input-limits)).
**Not covered:** other export versions, raw PostgreSQL/MariaDB dumps, thumbnails, archives, omitted recovery targets, startup, atomic snapshots, hostile filesystems, automatic repair, authenticated identity from digests, production recovery, independent operator/adoption evidence or tested WSL/macOS support; signatures bind evidence bytes to supplied trust inputs ([details](SECURITY.md)).

Security: [input and signing contracts](SECURITY.md).
Contributing: [reproduction commands](docs/CONTRIBUTING.md); [compatibility and size measurements](docs/COMPATIBILITY.md); [operator comparison protocol](experiments/operator_trial/README.md).
License: [MIT](LICENSE); [third-party notices](THIRD_PARTY_NOTICES.md); [tool disclosure](docs/TOOLS.md).
