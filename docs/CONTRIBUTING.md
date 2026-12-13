# Reproduce the v0.1.1 checks

[`.github/workflows/ci.yml`](../.github/workflows/ci.yml) installs the wheel and runs the native, browser and inventory checks; [`scripts/check.sh`](../scripts/check.sh) runs the build and unit tests below.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install .
RESTORESET_PYTHON="$PWD/.venv/bin/python" bash scripts/check.sh
.venv/bin/python scripts/cli_smoke.py
.venv/bin/python scripts/release_smoke.py --output /tmp/restoreset-release-proof
.venv/bin/python scripts/generate_demo_sample.py --check
```

[`native/test_release.py`](../native/test_release.py) checks copy-location input preservation and certificate tampering; [`tests/engine.test.mjs`](../tests/engine.test.mjs) compares native and WebAssembly classifications and witness paths.

[`native/test_recovery_drill.py`](../native/test_recovery_drill.py) checks copy-plan preflight in private staging. The [application recovery drill](../experiments/recovery_drill/README.md) includes six pinned public PDFs, the current Paperless checker, fresh imports, restarted HTTP downloads and four negative controls; its CI artifact contains command output and response digests.

```sh
.venv/bin/python -m unittest native.test_recovery_drill -v
.venv/bin/python experiments/recovery_drill/check.py
```
