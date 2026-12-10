# RestoreSet decision gate — 7 December 2026

**Verdict: no-go for feature expansion on the current differentiation claim.** The scoped technical checks passed; product differentiation did not. All seven Relate classifications matched a plain checker. Paperless detected additional problems outside our original-file scope. No customer demand, operator time saving, global originality or production readiness is established.

## What ran

Unpatched Paperless-ngx v2.20.15, pinned upstream commit `05e48b23166df7c7afe6f329b460b0511a89496c`. Real Django migrations, ORM models, filename-change signal, built-in sanity checker, and authenticated download/thumbnail routes ran on generated SQLite and media snapshots. The runner used Django's test client, not a deployed HTTP server. Two documents were seeded through the ORM; ingestion/OCR was bypassed. No customer data, PostgreSQL, live-crash reproduction or production infrastructure was used. The upstream tracked diff was empty.

The version and failure class were selected from [Paperless discussion 13148](https://github.com/paperless-ngx/paperless-ngx/discussions/13148). That discussion is evidence of a problem occurrence, not demand for RestoreSet. This experiment does not reproduce every condition in that report.

## Observations

| Restored candidate | Relate: originals | Plain: originals | Paperless checker | Newer originals recovered |
| --- | --- | --- | --- | --- |
| Old DB / old media | compatible | compatible | Clean | 1/2 |
| Old DB / new media | contradicted | contradicted | Error + warning | 0/2 |
| New DB / old media | contradicted | contradicted | Error + warning | 0/2 |
| New DB / new media | compatible | compatible | Clean | 2/2 |
| Old DB / new media, old paths retained | compatible | compatible | Warning | 1/2 |
| Corrupt original at expected path | contradicted | contradicted | Error | 1/2 |
| Missing thumbnail | compatible | compatible | Error | 2/2 |

“Compatible” means only declared schema and referenced original-file digest checks pass. The newer target is the separately known two-document set, not a completeness guarantee inferred from an older database. Thumbnail and orphan-file coverage differ between the checkers, so the built-in column is not a like-for-like accuracy benchmark.

- An internally consistent older backup recovered only one of the two newer originals. Consistency and recovery-goal coverage are separate questions.
- Retaining old paths let the older database's original-file checks pass while newer document coverage remained incomplete; Paperless warned about orphaned files.
- A corrupted original returned HTTP 200 with wrong bytes. Status-code success is not an integrity check.
- A missing thumbnail left original-file checks passing; Paperless reported an error and the real thumbnail route returned 404. The current checker has narrower coverage.

## What this permits us to claim

Relate can produce dependency witnesses for these scoped checks using real application artifacts. Seven scoped classifications agreed with returned original bytes and with the plain baseline. This is bounded functional evidence, not detection superiority or recovery certification. The plain checker reads SQLite and hashes files without Relate. No timing comparison was run.

The graph UI's value remains a hypothesis. Before expanding the product, an engineer unfamiliar with the case must compare it with a readable plain report on a recovery task. Record correctness, missed scope, mistaken conclusions and task time; do not substitute subjective praise for those observations.

## Reproduce

Use Linux with Python 3.12, Git, uv, and Paperless's documented system dependencies. This command sequence assumes those prerequisites are installed. Run from the RestoreSet repository; the cloned upstream and virtual environment stay outside it:

```sh
git clone --branch v2.20.15 --depth 1 https://github.com/paperless-ngx/paperless-ngx.git ../paperless-upstream
git -C ../paperless-upstream rev-parse HEAD
(cd ../paperless-upstream && uv sync --frozen --no-dev --no-default-groups)
uv pip install --python ../paperless-upstream/.venv/bin/python relate-db==1.5.0
../paperless-upstream/.venv/bin/python experiments/paperless_gate/run_gate.py --upstream ../paperless-upstream --output experiments/paperless_gate/runs/local-reproduction
```

The runner checks the commit and refuses an existing output directory. Inspect [the protocol](PROTOCOL.md), [runner](run_gate.py), [full results](runs/2026-12-07/results.json), per-case logs and persisted `.rl` graphs. Input snapshots and generated application state are retained in the run directory. These contain only synthetic documents and an unusable-password synthetic account. Django probes create session records, so post-probe SQLite files can differ from the recorded pre-probe hashes; pre-probe DB snapshots remain under `snapshots/`.

## Submission status

Current challenge: Context, connected. Recovery analysis is our application area, not a named track. Rules: https://relate.devpost.com/rules . Deadline rechecked 7 December: 11 December 2026 at 18:00 PST = 12 December at 03:00 WAT. Internal target: 11 December at 18:00 WAT.

Status update 10 December: public source/topics, installed CLI, fresh setup/CI, disclosure, desktop import guards and public demo access are available. Remaining: independent usefulness, real mobile coverage, representative operational validation, final eligibility confirmation and submission. Update 10 December: the current Site is public, the installed CLI and import guards are available, and the interactive examples include two manifests exported from this application experiment alongside the earlier controlled fixtures. The public repository is https://github.com/EdwinJdevops/restoreset . No final contest submission is claimed. A public checkout also carries a compressed raw-evidence archive for the complete run; extract `raw-evidence.zip` inside the run directory to inspect the raw snapshots, graphs and per-case logs described above.

Devpost's published demo guidance emphasizes showing working functionality early, a clear user/problem, readable realistic content and reliable judge access. Those presentation choices do not establish usefulness or improve detection. Source: https://info.devpost.com/blog/6-tips-for-making-a-hackathon-demo-video .
