# RestoreSet: first feasibility experiment

Historical feasibility record. The current Paperless scanner, public reproduction commands and validation status are documented in the top-level README, `SCOPE.md` and `docs/VALIDATION.md`. The original experiments below retain their narrower fixture scope.

Started 5 December 2026 for the Relate by Neo4j Hackathon. Solo entrant: Edwin Jonathan Chibuike. AI assistance: ChatGPT/Codex designed, implemented and executed this checkpoint. No earlier project source was reused.

This is a narrow local experiment, not a completed hackathon entry or production recovery tool. It asks whether a supplied application contract, SQLite snapshot and referenced files agree. It does not perform production restores, integrate with vendor backup products, prove backup consistency, or certify recoverability.

## Reproduce

Python 3.12 was used for the recorded run. From this directory:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m unittest -v
.venv/bin/python restoreset.py --output evidence/reproduction
.venv/bin/python multi_bundle.py --output evidence/multi-reproduction
```

The output directory must not already exist. Choose a new directory for another run. No credentials, model calls, cloud account or network access are required after installing the dependency.

## How Relate is used

The importer reads schema metadata and document references from actual SQLite files, and hashes the supplied local files. It builds `bundle -> database -> document requirement` relationships in the actual embedded Relate engine. A parameterized Cypher traversal returns each reachable requirement, its evidence, witness path and comparison result. Python aggregates those results. The graph is closed and reopened read-only before analysis; each case has a persistent `evidence.rl` file.

The graph file includes an import-completion marker and expected node/edge counts. Incomplete imports, empty contracts, disconnected nodes, duplicate IDs/edges, cycles and dependency paths beyond 16 edges are rejected. These checks detect accidental incompleteness, not malicious rewriting by someone who can alter the whole graph.

## Recorded outcomes

| Case | Graph outcome | Application read contract |
| --- | --- | --- |
| Matching artifacts | compatible | succeeds |
| Correct filename, wrong bytes | contradicted | fails |
| Referenced file absent from supplied bundle | contradicted | fails |
| Object inventory withheld | unknown | succeeds, but the checker lacks that evidence |
| Wrong database schema | contradicted | fails |

The Python traversal baseline agrees with Relate. There is no demonstrated speed, accuracy or commercial advantage over a plain checker. The graph's proposed value is inspectable dependency explanations; this still needs a user evaluation.

## Multi-application checkpoint

`multi_bundle.py` adds three controlled application scopes and a genuinely shared local file. Its four cases cover matching artifacts, shared corruption, withheld inventory and a changed database dependency. Each scope is checked against the plain Python baseline and the tiny application's actual read contract. `evidence/multi-run/results.json` records the results and witness paths.

The missing-evidence flag must be an explicit boolean. A missing flag in a persisted graph is rejected instead of silently becoming a compatible result. Unknown application scopes are rejected.

See `BUILD_DECISION.md` for the contest mapping, architecture, prior art, evidence boundaries and remaining gates.

`compatible` means only that these declared schema and file-digest checks passed. An unknown or contradictory result never becomes compatible merely because a dependency lookup is empty. A recorded file digest is not an authenticated attestation.

## Evidence and limits

`evidence/first-run/results.json` contains raw results, witness paths, graph/database hashes and the independent application's observed read result. `test-results.txt` records the verification run. `environment.json` records the interpreter, package version and platform.

The tiny application's schema requirement is explicit and fixed at version 2. The data is controlled and generated. There is no PostgreSQL, Kubernetes, Velero, Kasten, distributed transaction, recovery-point, encryption-key or production integration in this checkpoint. Do not infer support for them from the research links.

The importer supports flat regular filenames only. It rejects traversal and symlinks in the objects directory. It has not been hardened for arbitrary untrusted database files, oversized input, concurrent mutation, hostile file systems or Internet exposure. Keep input and graph stores local and trusted.

## Decision gates

1. Interview an engineer who performs recovery exercises; determine whether the explanation saves useful investigation work.
2. Compare a multi-dependency case against a simple manifest checker, without hiding baseline results.
3. Add a real application restore drill and record what the declared checks miss.
4. Inspect further prior art and competing entries before any novelty claim.
5. Finish independent installation, usable presentation and the submission package before claiming readiness.

## Sources

- Registration: https://relate.devpost.com/
- Official rules: https://relate.devpost.com/rules
- Python API guide: https://relatedb.ai/docs/guides/embed/python/
- Limitations: https://relatedb.ai/docs/reference/limitations/
- Velero's documented non-atomic-backup caveat: https://velero.io/docs/v1.19/how-velero-works/
- Kasten's documented data-only restore guardrails: https://docs.kasten.io/latest/usage/restore/
- PostgreSQL 17's configuration/WAL distinction: https://www.postgresql.org/docs/17/continuous-archiving.html

These sources establish relevant technical constraints and prior art. They do not establish incident frequency, customer demand, originality or winning odds.
