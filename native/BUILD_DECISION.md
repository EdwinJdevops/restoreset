# RestoreSet build decision — 5 December 2026

## Decision

Build a local recovery-bundle checker for an engineer preparing a recovery exercise. Its job is to explain which declared application scopes conflict with supplied artifacts, what evidence is missing, and the dependency paths behind each result.

This is the current product hypothesis. Customer demand, production usefulness and originality have not been established. Registration is confirmed by Edwin; no account-side registration verification was performed here.

## Contest fit

The published challenge is Context, connected, with no separately named submission tracks. Our project area is infrastructure recovery; that is our description, not an official track. The chosen store mode is single-file Relate.

The current rubric assigns connected context 30 points, functionality 25, usefulness 20, reproducibility 15 and creativity 10. We prioritize a complete, inspectable core workflow. Rules require meaningful Relate use, a new contest-period project, a public GitHub repository with topic `relate`, setup instructions and disclosure of significant AI assistance. We plan both a working reproduction and a public video of at most two minutes.

Sources: https://relate.devpost.com/ and https://relate.devpost.com/rules . Recheck before submission. The deadline is 11 December 2026 at 18:00 PST, which is 12 December at 03:00 WAT. Internal target: 11 December at 18:00 WAT.

## Problem evidence and prior art

- Velero documents that cluster backups are not strictly atomic: https://velero.io/docs/v1.19/how-velero-works/
- Kasten documents compatibility guardrails for data-only restores: https://docs.kasten.io/latest/usage/restore/
- PostgreSQL documents that WAL recovery does not restore manually edited configuration: https://www.postgresql.org/docs/17/continuous-archiving.html

These establish relevant constraints and existing solutions. They do not establish incident frequency or a commercial gap. No Velero/Kasten/PostgreSQL integration is implemented in this checkpoint. Existing tools must be credited, not portrayed as incapable of dependency checks.

## Core workflow and architecture

| Component | Responsibility | Evidence boundary |
| --- | --- | --- |
| Importer | Read actual snapshot schema/references and supplied file digests | Supports controlled SQLite schema and flat regular files only |
| Persistent Relate graph | Store application scopes, snapshots and required object versions with dependency edges | Reopened after writes; graph is trusted local input, not an authenticated attestation |
| Cypher checks | Traverse dependencies and return compatible, contradicted or unknown with witness paths | Evaluates declared requirements, not all possible recovery failure modes |
| CLI and evidence export | Present a result engineers can reproduce and inspect | Current CLI runs experiments; a general user-bundle interface remains to be built |

In the multi-application experiment, invoices and receipts share one actual local file; catalog uses another. Shared corruption should implicate exactly the first two. Changing the receipts database reference to the catalog artifact should change that result without changing the corrupted invoice bytes. Withholding shared inventory should yield unknown only for its dependents.

The plain Python traversal is an independent execution baseline, but it uses the same importer. It does not validate importer correctness. The application-read oracle executes each tiny app's fixed read contract on the generated SQLite/file bundle. This is not an independently developed production application or a full disaster-recovery drill.

## Engineering acceptance gates

1. **Observed checkpoint:** verify simple failures, correct scope isolation, unknown evidence propagation, graph persistence, missing edges and malformed evidence. Record the actual results rather than declaring success in advance.
2. **Real application:** adapt to an application developed independently of the checker; restore into a fresh directory and run its real functional checks. Record every falsely compatible result and its cause.
3. **Useful explanation:** another engineer investigates unfamiliar failures with the graph output and a plain manifest report. Record findings and confusion; do not invent time savings or user feedback.
4. **Reproducibility:** clean environment setup, pinned dependency, inspectable data store, public code, attribution and AI disclosure.
5. **Submission:** complete description, runnable core, two-minute video and repository topic. Finish by the internal target, leaving time for submission issues.

Gate 1 alone does not justify proceeding with a large interface. Gates 2 and 3 determine whether further product investment is warranted. If a simple manifest checker serves the intended user equally well, simplify the product or revise the hypothesis.

## Solo scope and operating limits

The initial user is a platform/operations engineer with an exported local bundle. There is no need for cloud credentials, a paid model API, a hosted service, autonomous remediation or production writes. No external messages were sent to prospective users.

The graph engine must fit the data in memory and has one writing process per persistent store; choose a per-bundle snapshot and single-process analysis. See https://relatedb.ai/docs/reference/limitations/ . No production scale, latency improvement, security certification or restore guarantee is claimed.

Importers will need explicit resource bounds, format validation and stable provenance before accepting arbitrary user data. The current trust assumptions exclude concurrent filesystem mutation, malicious SQLite files and hostile graph rewriting. Hashes detect differences under the stated assumptions; they do not authenticate whoever supplied the evidence.

## Delivery order

5 December: freeze the problem, run multi-application controls and publish the evidence checkpoint.

6–7 December: independent application restore exercise and minimal CLI importer. These are proposed work targets, not completed work or scheduled automation.

8–9 December: external user evaluation if a suitable engineer is available; use findings to refine the core output and limits.

10 December: clean reproduction and demonstration recording.

11 December: final review and submission by 18:00 WAT internal target.

Resources currently needed: the available local execution environment and the installed Relate package. Additional access should be requested only when a concrete next experiment requires it. The personal eligibility exclusion declaration remains unconfirmed; registration alone does not override the official rules.
