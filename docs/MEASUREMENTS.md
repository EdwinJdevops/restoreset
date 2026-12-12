# Recorded application and tool results

The [seven-case application experiment](../experiments/paperless_gate/runs/2026-12-07/results.json) used unmodified Paperless-ngx v2.20.15, synthetic documents and SQLite. `old_state.documents` contains document `1`; `new_state.documents` contains documents `1` and `2`. In `cases.old_db_old_media`, `stored_document_integrity` is true, download `1` has the expected digest, download `2` returns `404`, and `newer_target.recovered_ids` contains only `1` against required IDs `1` and `2`.

The [eight-case four-command comparison](../experiments/comparison/runs/v0.1.0/) reuses those seven combinations and adds `orphan_original`; every number below comes from those command captures.

## Human-readable verdicts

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

## Raw numbers

<!-- restoreset:raw-comparison:start -->
| Case | RestoreSet referenced originals | Orphan originals | Paperless exit / errors / warnings | sha256sum -c exit | restic check --read-data exit |
|---|---|---:|---:|---:|---:|
| old_db_old_media | compatible / 0 | 0 | 0 / 0 / 0 | 0 | 0 |
| old_db_new_media | contradicted / 1 | 2 | 0 / 1 / 3 | 0 | 0 |
| new_db_old_media | contradicted / 1 | 1 | 0 / 3 / 1 | 0 | 0 |
| new_db_new_media | compatible / 0 | 0 | 0 / 0 / 0 | 0 | 0 |
| old_db_retained_old_paths | compatible / 0 | 2 | 0 / 0 / 3 | 0 | 0 |
| corrupt_original | contradicted / 1 | 0 | 0 / 1 / 0 | 1 | 0 |
| missing_thumbnail | compatible / 0 | 0 | 0 / 1 / 0 | 1 | 0 |
| orphan_original | compatible / 0 | 1 | 0 / 0 / 1 | 0 | 0 |
<!-- restoreset:raw-comparison:end -->

`document_sanity_checker` logged errors for both path-mismatch cases and the missing-thumbnail case while returning exit `0`; the Paperless column counts `[ERROR]`/`[WARNING]` log lines, not distinct documents ([path-mismatch log](../experiments/comparison/runs/v0.1.0/old_db_new_media/paperless.stderr.txt), [missing-thumbnail log](../experiments/comparison/runs/v0.1.0/missing_thumbnail/paperless.stderr.txt)).

`sha256sum -c` checks the supplied component manifest, created before intentional byte corruption/removal/addition; it does not compare database references with paths or detect extra files absent from that manifest ([runner](../experiments/comparison/run.py)).

Each restic 0.18.1 repository was populated after its case mutation; `check --read-data` returned `0` for all eight repositories. These repository-integrity results do not establish application consistency, and are not scored as application faults missed by restic ([setup and raw commands](../experiments/comparison/README.md)).

The [v0.1.1 JSON captures](evidence/docs-v0.1.1/inspect.json) contain the database row in `checks[].source` and the path in `checks[].witness`; [locate output](evidence/docs-v0.1.1/locate.json) contains matching copies in `plan[].selected`. This describes the recorded output structure; the experiment did not establish superior detection or an independent operator benefit.
