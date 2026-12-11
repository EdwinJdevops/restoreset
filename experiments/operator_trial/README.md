# Synthetic operator comparison

This is a prepared pilot, not a completed user study. No human session is recorded in the repository. Automated smoke checks verify the recorder only.

## Question

Does a computed reference-to-candidate join help an engineer identify all matching-checksum locations without incorrectly authorizing repair? This tests the reconciliation mechanism. It does not measure the graph workbench, production recovery, market demand or willingness to pay.

The two generated cases have matched structures and fresh names/content. Each contains a renamed candidate, wrong bytes at the expected path plus a candidate elsewhere, an unlocated original and two duplicate candidate paths. Both reports include database references, reference status, MD5 and SHA-256 inventory values, byte sizes and the same trust/scope warning. One condition also includes computed candidate joins. Thus the underlying input facts are available to both conditions; the derived links are the intended intervention.

A seeded random assignment determines which condition is presented first. For multiple operators, use different seeds and balance the two orders. Report layout, order effects, familiarity and answer-entry time remain confounders. This is not a double-blind experiment. Participants should not inspect the answer key, case files, generator or other report before finishing.

## Run an author pilot

From a clone with the documented Python environment installed:

```sh
.venv/bin/python experiments/operator_trial/trial.py prepare --output operator-kit
.venv/bin/python experiments/operator_trial/trial.py run --kit operator-kit --participant-role author --output operator-results.json
```

The kit and result paths must be new. Preparation writes synthetic SQLite/files and reports; it uses no customer data. The recorder displays each report and requests all candidate paths for each document, followed by a repair-approval question. Enter comma-separated paths, or `NONE`. Timing starts immediately before the report is displayed and includes reading and answer entry. No data is uploaded.

For an engineer unfamiliar with the project and cases, use `--participant-role unfamiliar` instead of `author`. Role is self-declared, not identity-verified. Edwin's own pilot is an author pilot and cannot close the independent-operator gate. `automated` is reserved for recorder verification; no automated latency is evidence of human time saving.

Do not open `observer-answer-key.json` before completing the tasks. The recorder uses it only after both tasks. An observer can inspect it afterward to review grading. Public source cannot enforce blinding; record any prior exposure.

The CI run also publishes a synthetic `restoreset-operator-kit` artifact. It contains no participant responses. Repository setup remains the canonical route if the artifact is unavailable or expired.

## Evidence to collect

Preserve the local result JSON and note the operator's prior familiarity, task exposure, interruptions and allowed tools separately. Collect no names or employer/customer data by default. Results include correct candidate sets out of four per condition, false repair approval and measured session duration. The complete duplicate-path set is required; selecting one duplicate is incorrect.

A practical benefit needs correct bounded decisions and an explanation of reduced investigation/setup effort on a relevant task. Do not announce a time-saving percentage from one pilot, ignore incorrect decisions, hide the baseline, or call a unique MD5 match authenticated identity. If no useful difference emerges, stop product expansion.

The next operational comparison should include Paperless's own checker and the plain SQL/checksum workflow in a representative recovery process. The current pilot isolates candidate joining; it is not a complete head-to-head evaluation of Paperless.
