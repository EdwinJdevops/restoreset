# Selective-undo proposal gate

**Result: do not infer general selective undo from the current observation graph.** Five constructed checks passed, including failures of naive inverses and a positive control. This is a rejection test for a proposed capability, not a feature shipped in the CLI.

After installing RestoreSet, run from the repository:

```sh
.venv/bin/python experiments/rollback_gate/run_gate.py --output /tmp/restoreset-undo-review
```

The output directory must be new. SQLite writes occur only in memory. The output contains a real Relate observation store and JSON results. No live agent, external database, production data, network call, performance benchmark or vendor evaluation is involved. Historical amounts and actor labels are constructed inputs, not observed incidents.

A version guard catches the demonstrated later edits but does not compute a general safe compensation, discover derived reads, or reverse external side effects. Transaction and application semantics remain separate requirements.
