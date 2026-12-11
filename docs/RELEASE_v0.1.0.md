RestoreSet v0.1.0 adds orphan-original inventory, `locate` read-only backup plans, and `certify` / `verify-cert` / `verify-ledger` using OpenSSH signatures and predecessor hashes.

`experiments/comparison/runs/v0.1.0/` contains eight cases run through RestoreSet, Paperless v2.20.15, sha256sum and restic 0.18.1. The missing-thumbnail loss is retained. `README.md` comparison cells are generated from raw outputs.

`native/test_release.py` covers missing/flipped/unlocated documents, printed candidate paths, ambiguous MD5 matches, input preservation, certificate tampering, wrong keys, chain ordering and truncation. `scripts/release_smoke.py` exercises the installed commands on synthetic fixtures and discards the signing private key.

The wheel is built and tested by the same Actions run that creates this tag. Read the README Scope table and `SECURITY.md`; a signed evidence chain is not a recovery guarantee, and a matching backup copy is a candidate for review. Tool/development disclosure is in `docs/TOOLS.md`.
