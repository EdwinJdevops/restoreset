# RestoreSet learning modules

| Module | Reproduction and evidence |
|---|---|
| 1. Component integrity and database references | [Six checks passed. A Paperless reference still failed.](reference-consistency.md): captured checksum output, twelve-document CLI example, and matching-copy JSON. |
| 2. SQLite to native Relate and browser WebAssembly | [Architecture](../ARCHITECTURE.md) and [Cypher traversal](../QUERIES.md): persistent `evidence.rl`, manifest import, and witness rows compared by `tests/engine.test.mjs`. |
| 3. Copy candidates and signed evidence | [Seven CLI commands](../COMMANDS.md) and [input/signing contracts](../../SECURITY.md): read-only locate plans, predecessor hashes, and certificate tampering tests. |
| 4. Correctness before a time-saving claim | [Operator comparison](../../experiments/operator_trial/README.md): prepare two synthetic investigations and record candidate answers, repair approval, and reading/answer-entry time. |

The [eight-case table](../MEASUREMENTS.md) retains the thumbnail case RestoreSet misses. None of these modules establishes production recovery, independent operator benefit, or adoption; the exact v0.1.1 input sizes are in [Input limits](../ARCHITECTURE.md#input-limits).
