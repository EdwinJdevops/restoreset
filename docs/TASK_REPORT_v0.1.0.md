# v0.1.0 task report: commands, outputs, files

## Thesis

Strongest true version: `scan-paperless` checks declared database-to-file relationships, not application meaning in general. The mixed-snapshot rows below establish a relationship mismatch while the component SHA checks pass; they do not establish a universal advantage over backup software.

## 1. Four-command comparison

Executed from the repository:

```sh
.venv/bin/python experiments/comparison/run.py --upstream ../paperless-comparison --app-python ../paperless-comparison/.venv/bin/python --restoreset .venv/bin/restoreset --restic .tools/restic --output experiments/comparison/runs/v0.1.0
```

Output: all seven original combinations plus `orphan_original` have raw outputs for RestoreSet, unmodified Paperless `document_sanity_checker`, `sha256sum -c`, and `restic check --read-data`. `results.json` records unchanged common inputs and an empty tracked Paperless diff. The thumbnail case passes RestoreSet's original checks while Paperless logs one error and SHA exits 1. Paperless's command exits 0 despite logged errors, so both signals are retained. Fresh restic repositories capture each case after its mutation and all eight repository checks exit 0; this is repository integrity, not a missed application guarantee.

Files: `experiments/comparison/run.py`, `README.md`, `runs/v0.1.0/`, `scripts/bootstrap_restic.py`, `scripts/generate_readme.py`, `native/test_comparison.py`. `setup-attempt/` retains the initial interpreter-path/Django failure, excluded from the final matrix. The restic binary's official compressed asset SHA-256 was checked before execution.

## 2. Orphan originals

Captured command: `docs/evidence/v0.1.0-release/commands.json`, entry `scan`; raw output: `scan.stdout.txt`.

Output: `Result: CONFLICT`, `Unreferenced originals: 1`, and `unreferenced.txt` with SHA-256. Orphan files are those absent from **all explicit database filename references**, including soft-deleted rows. The `orphan_original` matrix row records one orphan while referenced originals remain compatible. `test_orphan_inventory_and_soft_deleted_reference` verifies the distinction.

Files: `collector.py`, `inventory.py`, `files.py`, `report.py`, `native/test_release.py`. Shared bounded file/inventory logic is used by the installed collector and the previous research harness; the harness remains reproducible.

## 3. Locate

Executed on retained synthetic fixtures:

```sh
.venv/bin/restoreset locate --evidence docs/evidence/v0.1.0-release/fixtures/evidence --backups docs/evidence/v0.1.0-release/fixtures/backup
```

Output: a selected `backup/originals/good.txt` path, captured_at, SHA-256 and `repair_authorized=false`. `locate-absent.stdout.txt` records literal `no good copy found` and exit 1. The unit tests cover missing originals, flipped originals with a newer bad copy, absence everywhere, dated ordering, actual readability of the printed path, tied different content with the same MD5, stale evidence and unchanged input bytes.

Files: `locate.py`, `evidence.py`, `cli.py`, `native/test_release.py`, `scripts/release_smoke.py`. `backup.json` requires a timezone-qualified `captured_at`; filesystem mtimes do not establish newest. Supplied dates and MD5 matches are not authenticated identity or repair permission.

## 4. Certificates

Executed:

```sh
.venv/bin/python scripts/release_smoke.py --output /tmp/restoreset-release-proof
```

Output: `11 installed commands matched expected exit codes; test private key discarded.` The retained command records contain exact invocations for `certify`, `verify-cert`, `verify-ledger`, `ssh-keygen -Y` signing/verification through the implementation, and a rejected tampered chain. The synthetic evidence, two public certificates, allowed-signers file and trusted test head are retained under `fixtures/`; the private key is not retained.

`native/test_release.py` verifies allowed signatures and matching evidence, rejects payload/signature/artifact tampering, wrong keys, reordered chains, missing intermediates, predecessor changes, truncation against an external head and output overwrites. Each non-genesis payload embeds SHA-256 of the complete previous certificate file. A certificate is a signed statement about evidence bytes and computed comparisons, not successful recovery. Trusted `allowed_signers` and expected-head inputs must be protected independently.

Files: `certificates.py`, `evidence.py`, `cli.py`, `native/test_release.py`, `scripts/release_smoke.py`, `docs/evidence/v0.1.0-release/`.

## 5. README

Executed:

```sh
.venv/bin/python scripts/generate_readme.py
.venv/bin/python scripts/generate_readme.py --check
```

Output: `Generated README.md from raw comparison outputs.` / `README matrix and text match generated evidence references.` The README retains the thumbnail loss, uses filenames/output values for product claims, has one Scope table, exactly three numbered author placeholders, the live CI badge, and an actual JPEG of the published workbench. The screenshot captures the dependency/source UI, not the new terminal-only commands. `docs/assets/workbench.capture.json` records the source URL, capture method and JPEG digest.

Files: `README.md`, `scripts/generate_readme.py`, `docs/assets/workbench.jpg`, `docs/assets/workbench.capture.json`, `native/test_comparison.py`. Required factual development/tool disclosure remains in `docs/TOOLS.md`; no unsupported authorship or recovery claim is substituted.

## 6. Main-branch cleanup and v0.1.0

The requested `SUBMISSION_DRAFT.md`, `RUBRIC_AUDIT.md` and `GEMINI_REVIEW_2026-12-10.md` are deleted from the release tree; historical commits are not rewritten. Their internal links point to this report. `pyproject.toml` and the installed version are `0.1.0`.

`.github/workflows/ci.yml` builds the wheel, runs checks and the installed command smoke, then a release job creates tag `v0.1.0` at that tested commit and uploads the wheel. Release creation is conditional on successful checks and the explicit release commit; it does not replace an existing release. Provider results, rather than this pre-publication document, establish whether publication succeeded.

Files: three deletions; `.github/workflows/ci.yml`, `pyproject.toml`, `__init__.py`, `docs/RELEASE_v0.1.0.md`.

## Verification and remaining boundaries

`docs/evidence/v0.1.0-checks.txt` records the static build, 10 browser tests and 31 native tests. docs/evidence/v0.1.0-boundaries.json records the 19-test bounded-inventory replay. docs/evidence/v0.1.0-application-gate.json records the separate full Paperless application rerun against the pinned upstream before the four-command comparison. Local and CI outputs establish only their exercised scope; no independent operator trial, production-readiness certification or completed hackathon submission is asserted.
