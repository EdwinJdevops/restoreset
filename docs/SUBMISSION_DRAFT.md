# Devpost entry draft — 10 December 2026

This is prepared submission text, not a submitted entry. Personal eligibility confirmation and final form review remain outstanding.

## Project name

RestoreSet

## Tagline

Offline recovery evidence: inspect the requirement behind a missing original.

## Problem and intended user

An operations engineer has a database backup and a directory of document files. Do those artifacts agree with the references in the database? Which document requirement conflicts, and which supplied record supports that conclusion?

Our reproducible example uses unmodified Paperless-ngx v2.20.15 with synthetic documents. Its real filename-change signal renames a document. Combining older metadata with newer media leaves an expected original path absent. An internally consistent older backup can also omit a newer document entirely. These are distinct questions: agreement within a supplied scope and completeness against a recovery goal.

## What we built

RestoreSet reads a frozen Paperless SQLite copy and its original files. The installable `restoreset` terminal command exports a persistent Relate graph, a browser manifest, findings, offline HTML and input digests. It supports Linux/WSL with Python 3.12 or later; setup and bounded tests are documented. The workbench runs actual Relate WebAssembly, lets an engineer inspect expected/observed values and dependency witnesses, and compares hypothetical observations while preserving original evidence. Import validation rejects malformed and oversized files without discarding the current valid analysis.

## Meaningful use of Relate

The native tool persists artifact requirements and REQUIRES relationships in an embedded `.rl` store and reopens it read-only for analysis. The browser rebuilds those declared relationships from a manifest using Relate WebAssembly. Parameterized Cypher returns reachable checks and witness paths. The native and browser implementations agree on six captured examples. No LLM, paid API or cloud account is required to run the project.

## What the evidence supports

The seven-case application experiment ran real Paperless migrations, models, its rename signal, built-in sanity checker and authenticated Django test-client download/thumbnail routes. Data and SQLite/media snapshots were synthetic; OCR, PostgreSQL and production recovery were not tested.

The plain checker agreed with our original-file classifications in all seven cases. Paperless's built-in checker detected additional thumbnail and orphan-file issues outside our scope. RestoreSet does not claim detection superiority. Whether the dependency explanation improves an unfamiliar operator's investigation remains unmeasured. A hypothetical matching value changes the model, not a backup or application.

## Try it

- Working demo: https://restoreset-workbench-edwin.shadyloom6.chatgpt.site/
- Public source: https://github.com/EdwinJdevops/restoreset
- Terminal setup: clone the repository, create a Python 3.12+ virtual environment and install `.` with pip. Run `restoreset demo --output ./evidence`, then inspect the store. Node.js is optional for the separate browser workbench.
- Persisted examples: `examples/paperless/`.
- Queries, security boundaries, measured results and reproduction are linked from the README.

## Judge walkthrough

1. Start with Paperless: mixed backup. Inspect the missing original filename and its metadata requirement.
2. Use the requirement selector or a graph node to inspect its source and witness path.
3. Simulate a matching observation. Observe Original: Conflict alongside the hypothetical result, then reset.
4. Open Paperless: matching backup or Shared conflict to inspect another case.
5. Export findings. The file carries original evidence and separately labelled hypothetical changes.
6. Review the seven-case report and its explicit comparison with existing checks.

The official rules permit a working-demo link or a video of up to two minutes. The recording outline in `docs/DEMO.md` is not a finished video.

## Tools, attribution and AI disclosure

Relate Python `relate-db==1.5.0`, browser `@relate/relate-wasm==1.5.0`, Python/SQLite, JavaScript/WebAssembly and GitHub Actions. The separate application experiment uses the pinned unmodified Paperless-ngx release and its dependencies. ChatGPT/Codex assisted with research, design, implementation, documentation and testing. No earlier project source was reused. Original RestoreSet code is MIT; third-party notices identify the engine and application licenses.

Solo entrant: Edwin Jonathan Chibuike. Started 5 December 2026. Challenge: Context, connected. Recovery analysis is the application area, not a separately named official track.

## Claims to exclude from the entry

Do not claim authenticated attestation, complete dependency discovery, proven recoverability, automatic remediation, production readiness, customer adoption, global novelty, a guaranteed score or a guaranteed win. Schema compatibility, encrypted documents, thumbnails, archives, orphan inventory, Kubernetes, KMS and object-store integration are outside the current scanner's scope.

## Before submitting

- Confirm personal eligibility, including the official employment/family/household exclusions.
- Check the current public repository's required `relate` topic, live CI, setup and disclosures.
- Open the final working demo and verify the core workflow.
- Review the final entry and any required attestations; do not assert eligibility on someone else's behalf.
- Complete the Devpost submission and verify its submitted state. No completed submission is currently claimed.

Official deadline: 11 December 2026, 18:00 PST = 12 December, 03:00 WAT. Internal target: 11 December, 18:00 WAT. Rules rechecked 10 December: https://relate.devpost.com/rules .
