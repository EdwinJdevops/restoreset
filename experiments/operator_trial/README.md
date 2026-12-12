# Comparing manual inventory joins with linked evidence

`trial.py` prepares two synthetic investigations with four document questions each. Both reports contain database references and the complete supplied backup originals inventory; the linked report also contains computed candidate joins. The four tasks cover a renamed original, wrong bytes at the referenced path with a candidate elsewhere, no candidate, and two matching paths ([generator](trial.py)).

The experiment measures candidate-selection correctness, false repair approval, and elapsed reading/answer-entry time. It does not compare fault detection with Paperless, restic, Borg, or Kopia; the [eight-case command comparison](../comparison/README.md) is a separate experiment.

## Prepare a local session

From the repository root, after installing the project as described in [Contributing](../../docs/CONTRIBUTING.md):

```sh
.venv/bin/python experiments/operator_trial/trial.py prepare --output operator-kit --seed 20261212
```

Preparation creates `report-A.txt`, `report-B.txt`, `tasks.json`, `observer-answer-key.json`, and two SQLite/originals/backup directories. Each case includes a persistent Relate store and `product-evidence.json` from `scan-paperless` and `locate`; the trial no longer calls the research-only reconciliation helper. Legacy kits without the product-workflow marker are rejected with exit `2`; prepare a new kit for this recorder. The seed reproduces the generated task assignment; omit `--seed` for a random assignment. No real documents or credentials are required, and `trial.py` uploads no data.

Before the timed session, the participant should not open either report, the case directories, or `observer-answer-key.json`. The recorder displays each report after its readiness prompt. For each document, enter every matching path separated by commas, or `NONE`; then answer whether a unique MD5 candidate alone authorizes repair.

```sh
.venv/bin/python experiments/operator_trial/trial.py run --kit operator-kit --output operator-results.json --participant-role unfamiliar
```

`unfamiliar` is a self-declared participant role, not identity verification. A participant who already inspected the solution should not be counted as unfamiliar with that session. Use a fresh output filename for another session; existing result files are never overwritten.

## Read a completed result

`operator-results.json` records the condition, candidate sets, `correct_candidate_sets` out of four, `false_repair_approval`, and `elapsed_seconds_including_reading_and_answer_entry` for each report. Check correctness and repair approval before comparing the two elapsed times. Keep wrong answers and incomplete sessions in the study record rather than selecting only successful sessions.

The paired reports reuse task structure, so learning, order, reading speed, and answer-entry time affect results. One faster session is an observation, not an established time-saving or adoption result. Repeat with unfamiliar Paperless operators and different seeds before drawing a workflow-benefit conclusion; this protocol defines no statistical significance threshold.

The current repository contains automated recorder checks, not verified independent operator sessions. The checks deliberately submit both correct answers and an incorrect candidate set with a false repair approval:

```sh
.venv/bin/python experiments/operator_trial/smoke.py
```

Expected final line:

```text
Automated recorder check passed; no human usefulness or timing result was produced.
```

Result files remain local and are excluded by `.gitignore`. Publish a session only with the participant's permission; omit personal identifiers and retain the self-declared-role and identity-verification fields.
