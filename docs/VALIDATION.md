# Validation record — 7 December 2026

This record distinguishes bounded functional evidence from product value and submission readiness. It does not promise a score, adoption or a defect-free tool.

## Completed evidence

- Fourteen native tests and six browser-engine tests passed. Browser tests exercise actual Relate WASM/native parity across six captured examples.
- The Paperless scanner exported seven persisted graphs. Their original-file classifications agreed with the seven-case application experiment. The latter used unpatched Paperless-ngx v2.20.15 and synthetic SQLite/media state, not customer data or a production crash.
- Public repository exists: https://github.com/EdwinJdevops/restoreset . Required `relate` and recommended `relate-neo4j-hackathon` topics are present. Original code is MIT; third-party notices and AI assistance are disclosed.
- Initial public-source commit `cc540b982c22e2ce4ec538895ee787d298d46035`: Evidence checks run `47782058233` concluded success, rechecked through GitHub on 7 December. Label/scope correction commit `78a2a17376b426b83aab76bb3047bc4ddd2bc509` also passed, run `47884865777`. Later commits require their own CI result.
- A fresh public clone completed `bash demo.sh`: dependency installation, build and all 20 lightweight tests. The loopback-server step was reached. The full Paperless application experiment is separate from this fast suite.
- The public raw-evidence archive was extracted and the documented mixed-backup scan reproduced a contradiction with exit code 1; generated output hashes matched. The seven scanner exports can be inspected directly under `examples/paperless/`.
- Desktop browser inspection: the mixed Paperless case showed a conflict and the actual required filename. What-if showed checks pass while preserving Original: Conflict; reset restored the conflict.
- Responsive-layout inspection: a 390-pixel iframe yielded a 375-pixel content viewport, with equal document and scroll widths. Source values and what-if controls remained readable. This is a desktop Chromium CSS check, not real mobile hardware testing.

- Browser file verification after correcting the sample link: the downloaded sample matched `data/sample.json`; browser import recalculated all three application scopes. A downloaded findings file preserved the complete evidence manifest, original states (conflict, conflict, pass), one hypothetical observation and hypothetical states (pass, pass, pass). See `docs/evidence/browser-file-check.json` for the captured file hashes. This verifies the supported manifest-in/findings-out workflow, not re-import of a findings envelope.
- Release version 3 was published successfully. An HTTP request with no authentication headers returned the workbench and fixtures with status 200; a browser loaded Relate 1.5.0, the Paperless conflict and corrected structural label. The subsequent sample-download fix must be included in the final deployed version.

## Remaining gates and acceptance evidence

| Gate | Current state | Required evidence to close |
| --- | --- | --- |
| G1: useful advantage | Not passed. Plain checker agrees in all seven cases; built-in Paperless checker covers extra faults. | An unfamiliar engineer compares recovery investigation with the workbench versus an equally informative plain report. Record correct decisions, missed scope, mistaken conclusions and task time. A small pilot is a usability signal, not market validation. |
| G2: browser files | Supported manifest import and findings export passed with verified bytes. The direct sample link was corrected to a Blob download after failed attempts; the precise original cause is not established. | Malformed and oversized inputs still need testing through the file picker; their validation guards are implemented. Findings-envelope re-import is not implemented or promised. |
| G3: release consistency | GitHub CI and public access passed for the named revisions; version 3 synchronized the workbench. | Publish the final sample-download correction, verify its exact commit's CI and final deployed assets. Verify latest results in Actions and the deployment response. |
| G4: device coverage | Desktop and narrow CSS layout inspected. | Verify the core workflow on a real mobile browser. macOS setup remains unverified. These checks must be reported with their actual scope. |
| G5: submission package | Public source, topic, setup and disclosures exist; video outline exists. No final submission is claimed. | Confirm personal eligibility exclusions, provide a judge-accessible working demo or video of at most two minutes, check setup/disclosures, complete the Devpost entry and verify its submitted state. |
| G6: post-hackathon adoption | Unverified. | Obtain permission to evaluate a sanitized real backup and evidence of a recurring operator need. Record adoption intent separately from synthetic correctness. No production claim before corresponding operational validation. |

The original-file detector does not validate schema compatibility, thumbnails, archives, orphan inventory, decryptability, completeness or cold-start behavior. PostgreSQL, OCR ingestion, Kubernetes, KMS and object stores are unsupported. Do not expand into these integrations merely to improve the pitch.

## Immediate order

Close release consistency and browser-file verification first; prepare the final demonstration from tested behavior. Independent user-value work can run alongside delivery if an operator is available. A negative operator result must change the product decision, not be hidden by visual polish.

Deadline: 11 December 2026 at 18:00 PST, equivalent to 12 December at 03:00 WAT. Internal target: 11 December at 18:00 WAT. Official rules: https://relate.devpost.com/rules .
