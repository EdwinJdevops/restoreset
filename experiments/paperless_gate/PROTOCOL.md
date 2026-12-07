# Recovery decision gate

Protocol reconstructed on 7 December 2026 from the earlier conversation's recorded protocol. The earlier raw run was not synchronized before scratch maintenance. This rerun will have fresh artifacts and provenance; it is not a reconstruction of old measured data.

Application: unpatched Paperless-ngx v2.20.15, commit `05e48b23166df7c7afe6f329b460b0511a89496c`. The source support report names this version: https://github.com/paperless-ngx/paperless-ngx/discussions/13148 . The failure class is an older database alongside newer/renamed document files.

Generate an older one-document state and a newer state with an actual application rename plus an added document. Seed through the real ORM; capture real SQLite snapshots and local files. Restore each pair into a fresh directory and use the real built-in checker and authenticated Django download/thumbnail routes. This tests independent application code on synthetic data, not production customer data, OCR ingestion or the reported PostgreSQL crash.

Seven cases: old DB/old media; old DB/new media; new DB/old media; new DB/new media; old DB/new media retaining old paths; corrupted original at the right path; missing thumbnail.

Compare original-file findings with a plain Python/SQLite checker, then compare with actual returned document bytes. Record built-in errors/warnings, hashes and dependency witnesses. Record coverage of the explicit newer document set separately from internal consistency. HTTP success alone is not an integrity assertion.

If the plain checker produces the same classifications, claim no detection advantage. Record gaps versus the built-in checker. A graph display does not establish usability improvement; that requires an independent operator. Demand, willingness to adopt and global originality cannot be inferred from this run.

The runner checks the upstream commit, refuses an existing output directory, uses generated isolated application state and stops on failed controls. No cloud infrastructure, real credentials or user documents are used. Additional scope requires additional evidence.
