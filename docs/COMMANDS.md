# RestoreSet commands

The released v0.1.1 [help transcript](evidence/docs-v0.1.1/help.json) records seven subcommands; [current source help](evidence/backend-scale-2026-12-13/source-help.json) records eight; [`cli.py`](../python/restoreset_cli/cli.py) defines the parser and exit decisions.

## Quickstart
Prerequisites: Python 3.12 on Linux; WSL execution has not been tested; OpenSSH is required for signing.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install https://github.com/EdwinJdevops/restoreset/releases/download/v0.1.1/restoreset_evidence-0.1.1-py3-none-any.whl
.venv/bin/restoreset demo --output evidence > demo.txt
.venv/bin/restoreset inspect evidence/evidence.rl > inspection.txt
head -n 5 inspection.txt
```

`inspect` exits `1` for the sample's three failing documents; `head` prints these exact lines ([capture](evidence/docs-v0.1.1/quickstart.stdout.txt)):

```text
RestoreSet | offline recovery evidence
Scope: 12 checks, stored MD5 vs actual file, read-only.
Result: CONFLICT
12 documents | 9 match | 3 fail
Failure classes: missing, byte-flipped, truncated
```

[Live workbench](https://restoreset-workbench-edwin.shadyloom6.chatgpt.site/) · [CLI reference](COMMANDS.md) · [Agent prompt and JSON contract](AGENT.md)

## Source-checkout subcommands

The current source adds `scan-export` and `--profile standard/large`; these are not in the released v0.1.1 wheel. [Install and reproduce the source additions](COMPATIBILITY.md).

| Subcommand | Required inputs | Additional flags | Success / non-passing / error |
|---|---|---|---|
| `demo` | `--output` | none | `0` created; `2` error |
| `scan-paperless` | `--database`, `--originals`, `--output` | `--profile standard/large` | `0` match; `1` conflict; `2` error |
| `scan-export` | `--export`, `--output` | `--profile standard/large` | `0` match; `1` conflict; `2` error |
| `inspect` | `store` | `--root`, `--format text/json/html`, `--output` | `0` match; `1` conflict/unknown; `2` error |
| `locate` | `--evidence`, `--backups DIR...` | `--format text/json` | `0` candidates/no failures; `1` missing/ambiguous; `2` error |
| `certify` | `--evidence`, `--key`, `--identity`, `--allowed-signers`, `--output` | `--previous` | `0` signed; `2` error |
| `verify-cert` | `certificate`, `--evidence`, `--allowed-signers` | none | `0` verified; `2` error |
| `verify-ledger` | `certificates...`, `--allowed-signers`, `--expected-head` | none | `0` verified; `2` error |

`locate` orders supplied `backup.json:captured_at` values, accepts 1–16 backup directories and prints a plan without copying files ([implementation](../python/restoreset_cli/locate.py), [tests](../native/test_release.py)).

`certify` signs namespace `restoreset-evidence-v1`; `--previous` embeds the preceding certificate file's SHA-256, and `verify-ledger` checks it against the supplied `--expected-head` ([implementation](../python/restoreset_cli/certificates.py), [tamper tests](../native/test_release.py)).

```sh
ssh-keygen -q -t ed25519 -N '' -f signing-key
printf 'operator ' > allowed_signers
cat signing-key.pub >> allowed_signers
.venv/bin/restoreset certify --evidence evidence --key signing-key --identity operator --allowed-signers allowed_signers --output cert-1.json
.venv/bin/restoreset certify --evidence evidence --key signing-key --identity operator --allowed-signers allowed_signers --output cert-2.json --previous cert-1.json
.venv/bin/restoreset verify-cert cert-2.json --evidence evidence --allowed-signers allowed_signers
head_sha=$(sha256sum cert-2.json | cut -d ' ' -f 1)
.venv/bin/restoreset verify-ledger cert-1.json cert-2.json --allowed-signers allowed_signers --expected-head "$head_sha"
```

The installed certificate commands print an OpenSSH installation hint and exit `2` if `ssh-keygen` is absent ([CLI tests](../native/test_cli.py)).
