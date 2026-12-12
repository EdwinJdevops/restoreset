# Six checks passed. A Paperless reference still failed.

The [`old_db_new_media` capture](../../experiments/comparison/runs/v0.1.0/old_db_new_media/) contains this actual `sha256sum -c` output:

```text
data/db.sqlite3: OK
media/documents/originals/Invoice A renamed.txt: OK
media/documents/originals/invoice-b.txt: OK
media/documents/thumbnails/0000001.webp: OK
media/documents/thumbnails/0000002.webp: OK
media/media.lock: OK
```

The frozen database still referenced `originals/invoice-a.txt`, which was absent from the newer media. RestoreSet reported that missing reference; unmodified Paperless-ngx v2.20.15 reported it too ([RestoreSet output](../../experiments/comparison/runs/v0.1.0/old_db_new_media/restoreset.stdout.txt), [Paperless log](../../experiments/comparison/runs/v0.1.0/old_db_new_media/paperless.stderr.txt)).

The checksum result describes agreement with a supplied component manifest. It does not establish that every path stored inside the database resolves. Conversely, discovering the missing reference does not establish which copy is authentic or authorize changing the database.

## Follow one reference through the architecture

```mermaid
flowchart TD
  D["Frozen SQLite rows"] --> C["collector: references and digests"]
  O["Frozen originals"] --> C
  C --> R["Persistent Relate evidence.rl"]
  C --> M["Evidence manifest"]
  R --> I["inspect: document and witness"]
  R --> L["locate: copy plan"]
  B["Supplied backup originals"] --> L
  M --> W["Relate WebAssembly workbench"]
```

[`collector.py`](../../python/restoreset_cli/collector.py) imports `Artifact` nodes and `REQUIRES` edges. [`inspect`](../../python/restoreset_cli/cli.py) queries the persistent Relate store; [`locate`](../../python/restoreset_cli/locate.py) joins failing document digests with a newly read inventory of supplied backup directories. The browser rebuilds a Relate WebAssembly graph from the manifest and displays matching-copy records already included in that manifest; it does not read local backup directories ([worker](../../src/worker.mjs), [copy panel](../../src/app.mjs)).

The [same Cypher traversal](../QUERIES.md) returns `source` and `witness` with the expected and observed values. A small dependency tree can also be represented with SQL or ordinary maps; the existing experiments do not demonstrate that a graph is required or faster.

## Run the twelve-document example

Prerequisites for these commands: Linux and Python 3.12. OpenSSH is needed only for the separate signing commands in the [CLI reference](../COMMANDS.md).

```sh
python3 -m venv .venv
.venv/bin/python -m pip install https://github.com/EdwinJdevops/restoreset/releases/download/v0.1.1/restoreset_evidence-0.1.1-py3-none-any.whl
.venv/bin/restoreset demo --output evidence
.venv/bin/restoreset inspect evidence/evidence.rl
```

`demo` creates twelve synthetic documents and actual SQLite/files on disk. `inspect` intentionally exits `1`, with this beginning of its output ([complete capture](../evidence/v0.1.1/inspect.stdout.txt)):

```text
RestoreSet | offline recovery evidence
Scope: 12 checks, stored MD5 vs actual file, read-only.
Result: CONFLICT
12 documents | 9 match | 3 fail
Failure classes: missing, byte-flipped, truncated
```

The generator deliberately removes document ten, flips one bit in document eleven, and truncates document twelve. Those fault labels describe how the sample was created, rather than diagnoses inferred from MD5 ([generator](../../python/restoreset_cli/demo.py), [tests](../../native/test_cli.py)).

Query the supplied backup without copying any files:

```sh
.venv/bin/restoreset locate --evidence evidence --backups evidence/backups/2026-12-11 --format json
```

The [recorded JSON](../evidence/docs-v0.1.1/locate.json) links `document:10` to `originals/document-10.txt` in the supplied backup. `selected.md5` agrees with its stored reference, and `selected.sha256` records the candidate's observed bytes; MD5 agreement does not authenticate identity. A missing candidate means none was found in the supplied backup roots, not that the document is irretrievable.

## Keep the comparison honest

The [eight-case comparison](../MEASUREMENTS.md) shows Paperless detecting the path-mismatch and orphan cases as well as a missing thumbnail that RestoreSet misses. Its captured command exits `0` even when its log contains errors, so the comparison counts error and warning log lines rather than treating exit `0` as a clean diagnosis.

Each restic 0.18.1 repository was created after its case mutation. A successful `check --read-data` therefore verifies that repository's contents; the experiment does not score restic as missing an application fault. Borg and Kopia were reviewed through their documentation, not executed in this comparison ([related-work record](../evidence/related-work-2026-12-12.json)).

A public [Paperless support report](https://github.com/paperless-ngx/paperless-ngx/discussions/13148) describes an older restored PostgreSQL database alongside newer media. That is evidence of a reported problem, not adoption of RestoreSet. The released v0.1.1 wheel accepts SQLite inputs with at most 124 active documents; it does not accept that report's PostgreSQL backup ([input limits](../ARCHITECTURE.md#input-limits)).

## Test whether the linked records help an operator

The [local operator comparison](../../experiments/operator_trial/README.md) presents identical categories of database and inventory information with or without computed candidate joins. Its recorder captures correctness, false repair approval, and elapsed reading/answer-entry time. Automated checks validate the recorder; independent workflow benefit remains unmeasured.

[Continue through the four learning modules](README.md) · [Source and installation](../../README.md) · [MIT license](../../LICENSE) · [tools and AI assistance](../TOOLS.md).

Source-checkout additions: [export-folder compatibility and the measured native profile](../COMPATIBILITY.md).
