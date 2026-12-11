# Third-party notices

- Relate Python `relate-db==1.5.0` and browser `@relate/relate-wasm==1.5.0`: Apache-2.0, https://github.com/relatedb/relate . The upstream license is retained in `third_party/RELATE_LICENSE`. Browser build output includes it. Engine source is not represented as original RestoreSet work.
- Paperless-ngx v2.20.15, commit `05e48b23166df7c7afe6f329b460b0511a89496c`: upstream GPL version 3 license, https://github.com/paperless-ngx/paperless-ngx . The experiment installs and executes the unmodified upstream application separately; its source and dependency environment are not vendored here. Generated experiment documents are synthetic. `experiments/paperless_gate/runs/2026-12-07/results.json` records source hashes and dependencies.
- GitHub Actions checkout v4.2.2, setup-node v4.4.0 and setup-python v5.6.0 are referenced by their verified full tag commit SHAs in the workflow. Their source remains in the official actions repositories under their respective licenses.

RestoreSet's original code and documentation use the MIT license in `LICENSE`. This does not relicense its dependencies. No third-party images, logos, fonts, model weights or customer documents are bundled by this project. AI assistance is disclosed in `docs/TOOLS.md`.
