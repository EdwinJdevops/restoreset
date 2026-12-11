# Input and signing contracts

`files.py` rejects symlink document paths, traversal and non-regular files; `inventory.py` rejects live SQLite WAL/journal sidecars and incomplete inventories. `native/test_scan_paperless.py` and `experiments/reference_resolution/test_bounded_probe.py` exercise these rejections.

`certificates.py` uses the OpenSSH namespace `restoreset-evidence-v1`; `verify-cert` checks the signature, artifact hashes and recomputed Relate result. `verify-ledger` checks each predecessor hash against an external `--expected-head`. Keep the signing key, `allowed_signers` and expected head outside shared evidence bundles.

`native/test_release.py` rejects payload/signature/artifact tampering, wrong keys, reordered chains and truncation against an expected head. Report security defects with synthetic SQLite/files; do not attach real documents or credentials.
