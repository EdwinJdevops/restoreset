# RestoreSet: final first-release scope

## Verdict

7 December 2026: the scoped technical gate passed on unpatched Paperless-ngx v2.20.15 with synthetic SQLite/file state. The differentiation gate failed: Relate and the plain checker agreed in all seven cases, and Paperless's built-in checker covered additional thumbnail and orphan-file problems. **Do not expand features on the current advantage claim.** Customer demand and an operator benefit remain unverified. See `experiments/paperless_gate/REPORT.md` and its raw results.

RestoreSet currently identifies which declared application scopes conflict with supplied artifacts, which observations are unknown, and the dependency paths supporting those findings. This is a developer preview; production readiness and operator usefulness remain unproven.

The project began on 5 December 2026 for the Relate by Neo4j Hackathon. The official challenge is Context, connected; infrastructure recovery is our application area, not a named contest track. Solo entrant: Edwin Jonathan Chibuike.

## Product size

One browser workbench and one native evidence toolchain, organized into five deliverables:

1. Evidence import: bounded JSON contracts in the browser and an exporter from the controlled native SQLite/file fixture format.
2. Graph checks: actual Relate execution, application-scoped traversals, conflict/unknown propagation and inspectable witness paths.
3. Interactive investigation: select an application or artifact and inspect required/observed values and their sources.
4. What-if comparison: simulate an observation while preserving original evidence and results.
5. Evidence delivery: export findings, native persistent graphs, reproduction instructions and a two-minute demonstration.

The browser engine is capped at 128 nodes, 256 edges, 16 application scopes, depth 16 and 2048 traversal visits. These are explicit prototype budgets; production scale has not been measured. Imported evidence is capped at 1 MiB. Browser analysis has a 15-second termination budget.

## What is working

- Native Relate 1.5.0 and persistent `.rl` evidence for five simple and four multi-application controlled cases.
- Browser Relate 1.5.0 recalculating results with actual WebAssembly, including hypothetical changes.
- Ten browser-side tests include six Relate tests that verify native/browser agreement on classifications and witness paths across six captured examples (including two Paperless exports), original-evidence preservation, missing evidence, malformed input, cycles/disconnected contracts and invalid hypothetical changes.
- Browser UI inspection verified shared conflicts, what-if comparison/reset, evidence withholding and changed-dependency behavior.
- A workbench with selectable Paperless and controlled service cases, import control, sample manifest, source-value inspector and JSON export.
- A bounded read-only Paperless SQLite/original-file scanner, seven persistent scanner exports, a local demo/check script, MIT license and third-party notices. Eighteen native tests pass, including the new scanner boundaries. This closes an existing evidence-delivery gap; it does not reverse the failed differentiation gate.

The main workflow was inspected at desktop size and in a 390-pixel iframe (375-pixel content width after its scrollbar). The narrow document had no horizontal overflow, and source values and controls remained readable. This is desktop Chromium responsive-layout evidence, not an Android/iOS hardware test. The sample download, file-picker import, recalculation and findings export were exercised in the browser; downloaded evidence and hypothetical state were verified. Malformed and oversized files were rejected through the browser picker on 10 December; previous valid evidence was preserved and clearly labelled. Findings-envelope re-import is not supported.

## Remaining acceptance work

1. Completed within a bounded scope: seven restore combinations on an independently developed application using its real migrations, rename signal, checker and authenticated download/thumbnail routes. Data was synthetic, stored in SQLite; OCR ingestion, PostgreSQL and production crash recovery were not tested. The current original-file detector showed no advantage over the plain baseline.
2. A bounded adapter now reads the supported Paperless SQLite metadata and original files. It is limited to 124 active unencrypted documents with explicit filenames, 64 MiB per file and 512 MiB total. No general infrastructure or production-backup discovery is implemented.
3. Another engineer's investigation of an unfamiliar case, compared with a plain manifest report.
4. Completed: public repository, required `relate` topic plus `relate-neo4j-hackathon`, initial remote Actions success, fresh public-clone demo setup and all lightweight tests, and the documented scan reproduced from the public raw-evidence archive. Remaining: real mobile-device testing, final demo and submission checks. Original code is MIT; dependency notices are included. Public repository: https://github.com/EdwinJdevops/restoreset .

## Why keep the idea

The observed experiments support correct dependency-scoped explanations within the implemented checks. Relate's connected-context rubric fits the intended workflow. The independent application experiment establishes a concrete recovery failure class, but does not justify a superior-detection claim or further feature expansion.

However, the plain traversal baseline produces the same results. No performance or accuracy advantage, customer demand, incident-frequency estimate, global originality or winning probability is established. Further product investment depends on whether the explanation is useful during an actual recovery task.

## User contract

Compatible means that the declared implemented checks pass. It is not a recovery guarantee. Missing observations remain unknown. Hypothetical changes do not repair source files. Source hashes detect differences under the stated trust assumptions; they do not authenticate the evidence supplier or discover omitted dependencies.

The browser has no evidence upload endpoint and evaluates supplied manifests locally. The examples and engine are static Site assets. The native toolchain works locally after dependency installation. No paid model API or cloud infrastructure account is required to execute the project.

## Submission plan

The current rubric allocates 30 points to connected context, 25 to functionality, 20 to usefulness, 15 to reproducibility and 10 to creativity. Evidence targets follow those requirements. Source: https://relate.devpost.com/ . Full conditions: https://relate.devpost.com/rules .

The deadline is 11 December 2026 at 18:00 PST, equivalent to 12 December at 03:00 WAT. Internal submission target: 11 December at 18:00 WAT. This is a delivery target, not an automated schedule.

The workbench is an engineering checkpoint. Site metadata reports public access, rechecked 7 December. Verify access to the final deployed version before claiming judge readiness. The public repository exists; final demonstration, eligibility confirmation and contest submission remain work. See `docs/VALIDATION.md` for the evidence and open gates.

## 10 December terminal and investigation release

The native implementation now ships as the installable `restoreset-evidence` Python package, version `0.2.0.dev0`, with the `restoreset` console command. `demo`, `scan-paperless` and `inspect` operate locally. An installed wheel is exercised outside the source checkout, including scanner pass/conflict behavior and unchanged database bytes. Text, JSON and self-contained script-free HTML are available; the scanner and demo also write persistent Relate stores, manifests and output digests. Historical `native/` commands remain compatibility wrappers around the packaged implementation.

The workbench puts the dependency graph next to a source inspector on wide screens and provides a labelled requirement selector. Narrow layouts stack these panels. These are workflow and distribution improvements, not new detection capabilities or evidence that the failed advantage gate passed. See `docs/TASK_REPORT_v0.1.0.md` and the current release record in `docs/VALIDATION.md`.

## 11 December v0.1.0 release record

The current package version is 0.1.0. The eight-row comparison, orphan-original inventory, read-only locate plans and SSH-signed certificate chain are documented with command captures in docs/TASK_REPORT_v0.1.0.md. The earlier 18-test/version counts above describe the 10 December checkpoint; docs/evidence/v0.1.0-checks.txt records the current 31 native and 10 browser tests, and docs/evidence/v0.1.0-boundaries.json records 19 boundary tests. Certificates bind the issuer to evidence bytes, not application recovery. The thumbnail detection loss and absence of independent operator evidence remain in the README Scope table.
