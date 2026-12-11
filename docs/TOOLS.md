# Tools and licenses

| Use | Tool / source |
|---|---|
| Native and browser graph execution | `relate-db==1.5.0`; `@relate/relate-wasm==1.5.0`; `pyproject.toml`, `package-lock.json` |
| Independent application comparison | Unmodified Paperless-ngx v2.20.15, commit `05e48b23166df7c7afe6f329b460b0511a89496c`; `experiments/comparison/runs/v0.1.0/results.json` |
| Byte/repository comparison | `sha256sum`; restic 0.18.1; captured version, init, backup and check outputs under `experiments/comparison/runs/v0.1.0/` |
| Headless browser verification | `@playwright/test==1.66.0`; `scripts/browser-check.mjs`; 390px and 1280px Chromium layouts |
| Evidence signatures | Installed OpenSSH `ssh-keygen -Y`; `certificates.py` and `native/test_release.py` |
| Development assistance | ChatGPT/Codex assisted research, design, implementation, tests and documentation. The runtime uses Relate 1.5.0 and does not call a model API. |
| License | Original code: `LICENSE`; dependency/application notices: `THIRD_PARTY_NOTICES.md` |

The test vectors in `test_bounded_probe.py` are the raw MD5 collision blocks published at https://www.mscs.dal.ca/~selinger/md5collision/ . No executable from that page is used. The local comparison restic asset was verified against GitHub release digest `680838f19d67151adba227e1570cdd8af12c19cf1735783ed1ba928bc41f363d` before extraction.
