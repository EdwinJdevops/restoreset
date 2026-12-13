# SQLite, Relate and the workbench

```mermaid
flowchart TD
  A["Frozen SQLite + originals"] --> B["collector"]
  B --> C["Relate evidence.rl graph"]
  B --> M["manifest.json"]
  C --> T["inspect / locate / certify"]
  M --> T
  M --> W["Browser WebAssembly workbench"]
```

The [collector](../python/restoreset_cli/collector.py) reads Paperless rows and original-file digests into `Artifact` nodes and `REQUIRES` edges.
`inspect` reopens `evidence.rl`; `locate` and `certify` also cross-check `manifest.json` against the graph ([implementation](../python/restoreset_cli/evidence.py)).
The browser runs the [same Cypher traversal](QUERIES.md) in Relate WebAssembly and displays supplied matching-copy records ([native/browser tests](../tests/engine.test.mjs), [display code](../src/app.mjs)).


## Input limits

| Input | v0.1.1 limit | Source |
|---|---|---|
| Paperless rows and files | 124 active rows; 4096 filename references; 256 files; 512 entries; depth 16; 64 MiB/file; 512 MiB total | [`inventory.Limits`](../python/restoreset_cli/inventory.py) |
| Locate roots | 1–16 supplied backups, sharing the 512 MiB read budget | [`locate`](../python/restoreset_cli/locate.py) |
| Browser manifest | 1 MiB | [`MAX_MANIFEST_BYTES`](../src/files.mjs) |
| Browser graph | 128 nodes, 256 edges, 1–16 roots, depth 16, 2048 traversal visits | [`validateBundle`](../src/engine.mjs) |
| Browser analysis | 15-second termination timer | [`analyze`](../src/app.mjs) |

The source checkout also supports non-split Paperless v2.20.15/MD5 and v3.6.0/SHA-256 export folders and the opt-in 1024-document native profile; [profile limits and measured runs](COMPATIBILITY.md) distinguish those additions from the released v0.1.1 wheel. Browser limits above remain unchanged.
