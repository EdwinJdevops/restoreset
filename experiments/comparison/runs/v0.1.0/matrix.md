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
