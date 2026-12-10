# External critique audit — 10 December 2026

## Decision

The overlap with Paperless's checker is real. It rules out a superior-detector pitch. The proposed universal AI-agent rollback pivot is not a validated differentiator: Rubrik already documents Agent Rewind, and RestoreSet does not capture the history required to implement it safely. Presentation should be case-first and source-backed, but visual polish cannot close the usefulness or production gates.

The supplied nine screenshots repeat several claims. This table addresses every distinct proposal or factual assertion, including the comparison cards. Vendor statements below establish documented competition, not independently benchmarked correctness or performance.

## Claim-by-claim review

| Claim or proposal | Verdict | Evidence and resulting decision |
| --- | --- | --- |
| Zero stars/forks means practically zero relevance | Invalid inference | Popularity is not a correctness, demand or usefulness test. Adoption is unverified; do not substitute star count for a user task. No current star/fork total is asserted here. |
| A solo hackathon project cannot be relevant to companies | Unsupported generalization | Team size and origin do not establish operational value. The current project still needs independent use and representative workload evidence. |
| Paperless already checks missing/corrupt originals | Correct, material | Its official sanity-checker documentation covers these and more. Our seven-case experiment independently found identical original-file classifications and broader built-in thumbnail/orphan coverage. Do not sell a replacement checker. [P][L] |
| RestoreSet only wraps the built-in checker | Imprecise | The collector reads SQLite/files and runs its own graph comparisons; it does not invoke the built-in command. Functional overlap remains. Independent implementation is not a value advantage. |
| Production readiness, demand and novelty are unproven | Correct | Local/CI correctness and synthetic application cases do not prove these. Disclosing limitations is evidence discipline, not proof of uselessness. |
| Enterprises only buy tools that save millions | Unsupported | No procurement or customer evidence was supplied. Remove the commercial claim. |
| Abandon Paperless; support PostgreSQL, Snowflake, S3 and Kubernetes | Reject for this release | These are different data models, permissions, consistency and recovery contracts. Adding names to a roadmap does not implement or validate them. Paperless is an independently developed application testbed, not evidence of an enterprise market. |
| Automatically fetch, quarantine and heal data | Separate high-consequence product | This needs authorization, before-images, identity, write/read dependencies, conflict detection, concurrency controls and tested compensation. The current tool deliberately executes no repairs. See the rollback counterexamples. [R] |
| A pretty graph alone is insufficient | Correct | The workflow must answer a concrete question and support it with source values. We reduced the introductory space and led with the actual renamed-file conflict. User preference/time saving still needs measurement. |
| Cryptographic proof of recovery will establish compliance and sales | Reject | SHA-256 detects differences under trust in the collector. It does not authenticate the producer, prove clean/complete/bootable recovery, satisfy an audit by itself, or establish demand. No regulatory certification is claimed. |
| Setup should not require a web server | Correct concern; already addressed | The installed Python CLI and script-free HTML report work without Node.js or an application server after installation. Clone/pip setup still has prerequisites. |
| Integration with CI is valuable | Plausible, technically available | The CLI has documented 0/1/2 exits and JSON. This enables an explicitly scoped check; it does not prove a team's desired policy or production suitability. |
| Rubrik, Veeam and AWS only handle whole servers / are blind to agent errors | False as a blanket claim | Rubrik documents Agent Rewind. Veeam documents PostgreSQL point-in-time database recovery with WAL prerequisites. AWS documents restore testing and additional validation. Their scope/limitations differ; do not invent equivalence or infer that each supports every agent/database. [R][V][A] |
| Only multi-cloud mapping can win; same timestamp proves consistency | Unsupported and technically insufficient | No winning probability is established. Matching wall-clock times are not an application-consistent recovery cut across independent transactions and object versions. Coordination and application invariants must be established. |
| Every Silicon Valley startup deploys agents with database writes | Unsupported absolute | No population evidence was supplied. The existence of agent write failures does not establish universal adoption or demand for our tool. |
| Traditional backups are useless for silent corruption / always erase all later work | False as an absolute | Point-in-time recovery and staging/reconciliation are relevant mechanisms; capabilities vary. Do not conflate restoring a historical copy with overwriting a live system. [V][A] |
| Four thousand records, three days, hours versus seconds | Illustrations, not our measurements | No workload or benchmark supports these numbers for RestoreSet. Remove speed, RPO and data-loss comparisons. |
| Rename the product AI Agent Rollback & State Forensics | Reject as current positioning | RestoreSet records supplied artifact comparisons, not agent actions. A title cannot confer missing provenance or rollback capability. |
| Current graph maps exact causal row/action dependencies | False for the implementation | Nodes/edges describe declared recovery requirements. There are no actor identities, committed transaction records, read sets, row before-images or complete side-effect lineage. |
| Reverse only a bad chain while preserving valid data | Unimplemented and not implied by graph traversal | A later human edit can be overwritten by an inverse. Equal current values can hide intervening edits. Two different histories can yield identical observed graphs but require different decisions. [E] |
| A zero-config MCP/database proxy can record every mutation | Unsubstantiated | A tool call is not a committed transaction. Retries, alternate clients, triggers, failed/partial operations and external effects complicate capture. PostgreSQL logical decoding also has replica-identity-dependent old-row availability. [G] |
| Nobody offers a visual rollback preview | Contradicted by documented competition | Rubrik's November 2026 description includes a proposed change plan, approval, selective rewind and overlapping-edit handling. The update is described as Early Access, not a verified universal capability. [R] |
| Rust/Go and a single binary are necessary; Python is inherently unsuitable | Unsupported without requirements/profiling | Distribution and runtime behavior matter. No measured bottleneck justifies a rewrite. The current wheel and installed CLI are tested on Linux; WSL/macOS are not tested here. |
| `brew install restoreset` works | Not our distribution | We have not published a Homebrew formula. Use the documented repository install. Do not advertise a nonexistent release channel on our behalf. |
| Five thousand developers imply $50k/year enterprise contracts | Speculation | Neither users, willingness to pay nor pricing research supports this funnel. Do not publish it as a forecast. |
| Strong story and appealing presentation matter | Supported presentation principle, no win guarantee | Devpost advises showing the working app in the first ten seconds, making the user/problem clear, showing readable realistic behavior and covering the rubric. [D] |
| Every validation can be marked crossed now | False | Independent operator usefulness, representative real backups, broader operational hardening, device coverage, personal eligibility and final submission remain open. A test count is not a production certification. |

## What the new experiments establish

`experiments/rollback_gate/run_gate.py` runs five constructed checks against temporary SQLite state and a real persisted Relate observation graph: unconditional inverse overwrites a human edit; a same-value guard permits an unsafe ABA case; a revision guard refuses that case; an isolated-write positive control succeeds; and two histories with identical supplied before/after observations require different decisions. Assertions passed. This is a counterexample exercise, not a production recovery system or vendor evaluation.

`experiments/reference_resolution/run_probe.py` replays the existing seven-case raw application archive. In the mixed backup it linked absent `invoice-a.txt` to a same-MD5 candidate at `Invoice A renamed.txt`, retaining the observed candidate's SHA-256. The genuinely unlocated-document control remained unresolved in the scanned originals. Assertions passed. This is a research-only digest join, not a new application run, supported CLI feature, approved repair, collision/duplicate validation or novelty proof.

A concrete next hypothesis is **offline reference reconciliation**: distinguish an absent referenced path from content that is present under another path, then retain an inspectable candidate without changing files. Existing checksum matching and manual recovery guides are relevant prior art. The prospective benefit is less manual reconciliation/setup alongside the application's checker, not superior corruption detection or a demand that engineers replace their tools.

## Decision gate for that hypothesis

Before adding it to the supported CLI, test duplicate matches, differing content with colliding/untrusted metadata, unreadable inputs, path/symlink boundaries, inventory budgets and retained evidence. Do not turn a candidate into checks pass. An absent candidate means absent within the searched scope, never irretrievably lost.

Then ask an unfamiliar operator to identify the missing-reference case, candidate location, remaining missing document and permitted next action. Compare with an equally informative plain report/inventory and the application's own checks. Record setup effort, correct decisions, false certainty and task time. There is no completed operator trial or customer interview. If no practical benefit emerges, stop the expansion rather than switching to another grand claim.

## Presentation and release decisions

The opening now tells one actual captured story: a real Paperless rename, an older database reference and newer media. Other cases sit behind a compact case switcher. The source panel remains next to the graph, and matching values are labelled checks pass rather than recovered. The measured completeness distinction is visible with its independent-target qualifier. No fabricated logos, customers, testimonials or enterprise benchmarks are added.

The submission remains about meaningful Relate use, working functionality, usefulness, reproducibility and creativity with weights 30/25/20/15/10. Automatic healing, a native binary, MCP and production certification are not stated entry requirements. The working demo/at-most-two-minute video still needs honest scope and disclosures. Deadline: 11 December 2026 18:00 PST / 12 December 03:00 WAT. [H]

## Sources

Checked 10 December 2026. Full-page retrieval of Paperless documentation failed in the search service; the official-domain indexed excerpt exposed the sanity-checker section. The seven-case pinned-source application experiment provides separate local evidence. Vendor sources describe vendor capabilities, not an independent head-to-head benchmark.

- [P] Paperless administration: https://docs.paperless-ngx.com/administration/#sanity-checker
- [L] Local application evidence: ../experiments/paperless_gate/REPORT.md and ../experiments/paperless_gate/runs/2026-12-07/results.json
- [R] Rubrik, 17 November 2026, selective rewind and Early Access scope: https://www.rubrik.com/blog/company/26/11/agent-rewind-undo-agent-action-keep-everyones-work ; August 2025 announcement: https://www.rubrik.com/company/newsroom/press-releases/25/rubrik-unveils-agent-rewind-for-when-ai-agents-go-awry
- [V] Veeam PostgreSQL point-in-time/WAL requirements: https://helpcenter.veeam.com/docs/vbr/userguide/vep_export_specify_restore_point.html
- [A] AWS Backup restore testing and optional validation: https://docs.aws.amazon.com/aws-backup/latest/devguide/restore-testing.html
- [G] PostgreSQL logical decoding and old row versions: https://www.postgresql.org/docs/current/logicaldecoding.html
- [E] Our new counterexamples: ../experiments/rollback_gate/run_gate.py and ../experiments/rollback_gate/runs/2026-12-10/results.json
- [D] Devpost demo guidance: https://info.devpost.com/blog/6-tips-for-making-a-hackathon-demo-video
- [H] Official contest rules: https://relate.devpost.com/rules
