# RestoreSet — Paperless backup evidence

A consistent old backup recovered 1 of 2 newer originals in the [Paperless application experiment](../experiments/paperless_gate/runs/2026-12-07/results.json). In the [mixed-snapshot comparison](../experiments/comparison/runs/v0.1.0/old_db_new_media/), component SHA-256 checks passed while a database reference failed.

RestoreSet reads Paperless SQLite references and original-file MD5 values, writes `evidence.rl`, and shows the failing document with its Relate dependency witness. The same [12-document sample](../data/sample.json) runs in the CLI and workbench: nine matching originals, one missing original, one bit flip and one truncation; [`inspect` exits 1](evidence/v0.1.1/inspect.stdout.txt).

`locate` prints the newest supplied backup copy matching the expected MD5 and its observed SHA-256; [tests](../native/test_release.py) cover missing, flipped and absent-everywhere originals without copying files. `certify`, `verify-cert` and `verify-ledger` use `ssh-keygen -Y`, predecessor hashes and external signing trust inputs; the same tests reject tampering and truncated chains.

Relate 1.5.0 executes the [Cypher traversal](QUERIES.md) in native persistent stores and browser WebAssembly. The [browser tests](../tests/engine.test.mjs) compare classifications and witness rows with the captured native results. The [eight-case matrix](../README.md#eight-cases-four-commands) retains the missing-thumbnail case that RestoreSet does not detect.

[Working demo](https://restoreset-workbench-edwin.shadyloom6.chatgpt.site/) · [Source and installation](../README.md) · [1280px screenshot](assets/workbench-1280.png) · [390px screenshot](assets/workbench-390.png).

Built with Python 3.12, Relate 1.5.0, SQLite, JavaScript/WebAssembly and OpenSSH; [third-party tools and licenses](TOOLS.md). ChatGPT/Codex assisted research, design, implementation, tests and documentation; the runtime makes no model API calls and requires no model key, as recorded in `TOOLS.md` and the package dependencies.
