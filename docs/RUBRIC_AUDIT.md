# Scope and rubric audit — 10 December 2026

## Decision

Release **RestoreSet — offline recovery evidence**, a developer preview with three deliverables: an installable terminal command; an interactive source-level evidence workbench; and reproducible artifacts/tests plus a concise judge walkthrough. Do not present it as a disaster-recovery platform or certification system.

The particular supported problem is agreement between a frozen Paperless SQLite database's document references and the supplied original files. The user is an engineer reviewing a recovery set. A mismatch is a finding about supplied artifacts, not proof of an underlying incident's root cause or an automatically safe fix.

## Official rubric versus current evidence

| Criterion | Weight | What we can demonstrate | Main limitation |
| --- | --- | --- | --- |
| Relate and connected context | 30 | Real persistent embedded stores; parameterized traversal and witnesses; browser WASM/native agreement; scoped what-if | The declared graph does not discover omitted dependencies. A plain checker agrees on detection. |
| Functionality and completeness | 25 | Installed CLI, bounded collector, persisted inspection, human/JSON/offline HTML reports, interactive source values and guarded import | Only the declared Paperless original-file adapter and controlled contracts are supported. |
| Usefulness | 20 | Reproduced application mismatch, inspectable source paths, portable offline evidence | Independent operator benefit, customer adoption and willingness to pay are unverified. |
| Documentation and reproducibility | 15 | Clone/install path, wheel installation smoke outside checkout, prebuilt `.rl` samples, pinned engine, raw evidence | Real mobile and macOS behavior remain unverified; setup is not dependency-free. |
| Creativity | 10 | Portable evidence plus dependency investigation across terminal/browser surfaces | No global novelty or defensible score estimate is established. |

Source checked 10 December: https://relate.devpost.com/rules . Judges decide scores; this table is not a prediction. MCP, an LLM and Kubernetes integration are examples of possible product usage, not mandatory features in the rules.

## Criticism that changes the implementation

The earlier project had a Python scanner but poor terminal distribution: long script paths, a UI-led README and no installed command. That is corrected with `pip install .`, the `restoreset` console entry point and a wheel-install smoke check. VS Code is an editor: the same CLI runs in its Linux/WSL terminal; a separate extension is not needed for this task.

The earlier landing-page presentation separated the graph from source values below the fold. The workbench now places investigation and source inspection together on desktop, adds an accessible requirement picker and exposes terminal instructions. This improves the workflow structure; it does not establish user preference or measured time savings.

The user's scope combines hackathon delivery, production disaster recovery, CNCF acceptance, commercial adoption and patent protection. Those require different evidence and time horizons. Attempting all of them before the deadline would make the current claims less defensible. The release is bounded and reviewable; unsupported integrations and automatic recovery patches are excluded.

## What remains decisive

1. An unfamiliar operator must compare the tool with an equally informative plain report. Record correctness, missed scope, mistaken conclusions and task time. Do not hide the baseline or imply that one pilot proves a market.
2. Production claims require validation against representative real backups, operational budgets and the documented threat model. Current synthetic correctness does not meet that bar.
3. CNCF has a separate Sandbox application and review process. A public repository and a successful hackathon submission are not acceptance: https://contribute.cncf.io/projects/submit-project/ .
4. Patentability is not established. WIPO identifies novelty and inventive step as conditions and warns that public disclosure can affect novelty, with jurisdiction-dependent exceptions. The repository is already public. Get qualified patent advice before assuming a filing remains available or commercially justified: https://www.wipo.int/en/web/patents/protection . No filing or license change is performed here.

## Submission boundary

The entry must have a public repository with the `relate` topic, meaningful Relate use, runnable setup, a working demo or video up to two minutes, and third-party/AI disclosure. Personal eligibility exclusions still require the entrant's confirmation. No final submitted state has been verified.

Deadline: 11 December 2026 at 18:00 PST = 12 December at 03:00 WAT. Internal target: 11 December at 18:00 WAT. The portable CLI/HTML demo is a reproducible fallback to a hosted UI; it is not a claim that judges will accept an incomplete entry.
