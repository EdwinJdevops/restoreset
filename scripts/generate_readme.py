"""Generate README comparison cells exclusively from captured command outputs."""
import argparse
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("comparison", ROOT/"experiments/comparison/run.py")
comparison = importlib.util.module_from_spec(spec);spec.loader.exec_module(comparison)


def render():
    matrix = comparison.generate_matrix(ROOT/"experiments/comparison/runs/v0.1.0")
    return '''# RestoreSet v0.1.0

[![Evidence checks](https://github.com/EdwinJdevops/restoreset/actions/workflows/ci.yml/badge.svg)](https://github.com/EdwinJdevops/restoreset/actions/workflows/ci.yml)

**`invoice-a.txt` was renamed; `db-old.sqlite3` still references its old path.**

In `old_db_new_media`, every supplied component matches `component-SHA256SUMS`, yet RestoreSet prints `CONFLICT`: the database reference and supplied originals disagree. [Raw commands and outputs](experiments/comparison/runs/v0.1.0/old_db_new_media/).

`scan-paperless` writes that relationship into `evidence.rl`; `locate` prints the newest checksum-matching backup candidate; `certify` signs the evidence and links the previous certificate's SHA-256. [11 installed command captures](docs/evidence/v0.1.0-release/commands.json) · [live workbench](https://restoreset-workbench-edwin.shadyloom6.chatgpt.site/).

![workbench.jpg: document 1, expected original path, observed absent, and the Relate dependency witness](docs/assets/workbench.jpg)

`workbench.jpg` captures `documents_document:id=1`, `originals/invoice-a.txt`, and `observed: absent`; [capture record](docs/assets/workbench.capture.json).

## Run v0.1.0

```sh
git clone https://github.com/EdwinJdevops/restoreset.git
cd restoreset
python3 -m venv .venv
.venv/bin/python -m pip install .
.venv/bin/restoreset demo --output evidence
.venv/bin/restoreset inspect evidence/evidence.rl --format json
```

`demo` exits `0` after creating `evidence.rl`, `manifest.json`, `findings.json`, `report.html`, and `SHA256SUMS.json`; the intentionally conflicting `inspect` exits `1`. [Installed CLI checks](scripts/cli_smoke.py).

## One missing reference, one orphan original

`scripts/release_smoke.py` generates synthetic SQLite/originals, runs the installed commands, and retains reproducible evidence with the test private key discarded:

```sh
.venv/bin/python scripts/release_smoke.py --output demo-v0.1.0
.venv/bin/restoreset locate --evidence demo-v0.1.0/fixtures/evidence --backups demo-v0.1.0/fixtures/backup
.venv/bin/restoreset verify-cert demo-v0.1.0/fixtures/cert-2.json --evidence demo-v0.1.0/fixtures/evidence --allowed-signers demo-v0.1.0/fixtures/allowed_signers
```

`scan.stdout.txt` reports `document:1`, `observed: absent`, and `Unreferenced originals: 1`; `locate.stdout.txt` selects `backup/originals/good.txt`. [Captured scan](docs/evidence/v0.1.0-release/scan.stdout.txt) · [captured locate plan](docs/evidence/v0.1.0-release/locate.stdout.txt).

`locate-absent.stdout.txt` prints `no good copy found`; `native/test_release.py` covers missing originals, flipped bytes, absent-everywhere, timestamp handling, MD5 ambiguity, and unchanged input bytes.

## Eight cases, four commands

`experiments/comparison/run.py` runs the 7 captured recovery combinations plus `orphan_original`; `scripts/generate_readme.py` derives every cell below from raw command records, checker output and `restoreset-findings.json`.

<!-- comparison:start -->
''' + matrix + '''
<!-- comparison:end -->

`Paperless exit / errors / warnings` counts `[ERROR]` and `[WARNING]` log lines: its `document_sanity_checker` returned `0` even when it logged an error. [Paperless corruption output](experiments/comparison/runs/v0.1.0/corrupt_original/paperless.stderr.txt).

`missing_thumbnail` is a RestoreSet loss: referenced originals pass, Paperless logs `1` error, and `sha256sum -c` exits `1`. [All raw outputs and input hashes](experiments/comparison/runs/v0.1.0/) · [comparison setup](experiments/comparison/README.md).

## Signed evidence, chained certificates

`certify --evidence E --key K --identity I --allowed-signers A --output C` uses `ssh-keygen -Y sign` in namespace `restoreset-evidence-v1`; `--previous C0` embeds the previous certificate's SHA-256. [Certificate implementation](python/restoreset_cli/certificates.py) · [certify-2 output](docs/evidence/v0.1.0-release/certify-2.stdout.txt).

`verify-cert C --evidence E --allowed-signers A` verifies the signature, artifact hashes and computed graph result; `verify-ledger C1 C2 --allowed-signers A --expected-head H` checks order, predecessors and the external head. [Tamper tests](native/test_release.py) · [rejected tampered ledger](docs/evidence/v0.1.0-release/verify-tampered-ledger.stderr.txt).

## Scope

| Contract | v0.1.0 boundary | Repo evidence |
|---|---|---|
| Inputs | Frozen, trusted, non-sensitive local Paperless v2.20.15 SQLite and explicit unencrypted original references; no atomic snapshot or hostile-filesystem guarantee | `inventory.py`, `SECURITY.md` |
| Inventory | 124 active documents; 4096 all-row references including soft-deleted rows; 256 files; 512 entries; depth 16; 64 MiB/file; 512 MiB total | `inventory.Limits`, `test_bounded_probe.py` |
| Orphans | Files under `originals/` absent from all explicit database filename references; advisory inventory, separate from referenced-file exit status | `test_orphan_inventory_and_soft_deleted_reference` |
| Locate | 1–16 backups; shared 512 MiB read budget; timezone-qualified supplied `backup.json:capture​d_at` selects newest; MD5-only matches remain candidates; no copies | `locate.py`, `test_release.py` |
| Checksums | MD5 follows the supplied Paperless field; observed SHA-256 does not authenticate an independently expected original | `test_single_colliding_candidate_does_not_establish_identity` |
| Comparison baseline | `component-SHA256SUMS` is captured before case mutations; restic 0.18.1 repositories are created after each case's mutation, then `check --read-data` verifies repository integrity | `results.json:contracts`, raw restic init/backup/check outputs |
| Application coverage | Referenced originals and orphan originals; thumbnails, archives, omitted-document recovery goals and application boot are outside this scanner | `missing_thumbnail`, `old_db_old_media`, `REPORT.md` |
| Signatures | `allowed_signers` and `--expected-head` are external trust inputs; signatures bind evidence bytes and issuer, not successful recovery or a globally append-only log | `certificates.py`, tamper/chain tests |
| Runtime | Linux / Python 3.12 tested with Relate 1.5.0; OpenSSH required for certificate commands; WSL/macOS and production recovery remain unverified | `pyproject.toml`, CI, `commands.json` |
| Browser | Supplied manifests are evaluated in Relate WASM; what-if preserves originals and changes only simulated observations | `tests/engine.test.mjs`, `app.mjs` |
| Usefulness | Synthetic cases and automated checks; no independent operator result or customer-adoption measurement | `experiments/operator_trial/README.md` |

## WHY I BUILT THIS

1. [Edwin: the incident or task that made this problem personal.]
2. [Edwin: the specific manual step you wanted to eliminate.]
3. [Edwin: the evidence that would make you continue or stop.]

## Reproduce v0.1.0 checks

```sh
RESTORESET_PYTHON="$PWD/.venv/bin/python" bash scripts/check.sh
.venv/bin/python scripts/cli_smoke.py
.venv/bin/python scripts/release_smoke.py --output /tmp/restoreset-release-proof
.venv/bin/python scripts/generate_readme.py --check
```

`native/test_release.py` tests certificate payload/artifact/signature tampering, wrong keys, reordered chains, missing intermediates and truncated ledgers; `.github/workflows/ci.yml` builds and tests the wheel before the `v0.1.0` release job.

`LICENSE` covers original code; [third-party notices](THIRD_PARTY_NOTICES.md), [tool inventory](docs/TOOLS.md), and [per-task command/output/file report](docs/TASK_REPORT_v0.1.0.md) retain the release provenance.
'''.replace('capture​d_at','captured_at')


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--check',action='store_true');args=parser.parse_args()
    generated=render()
    if args.check:
        if (ROOT/'README.md').read_text()!=generated: raise SystemExit('README differs from raw-output generation')
        print('README matrix and text match generated evidence references.')
    else:
        (ROOT/'README.md').write_text(generated)
        print('Generated README.md from raw comparison outputs.')
