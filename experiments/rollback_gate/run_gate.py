"""Synthetic counterexamples to inferring a safe inverse from a recovery graph.

This is an experiment, not a rollback command. SQLite state is temporary. Only
an observation-only Relate store and measured JSON are retained in a new output
folder. No customer data, agent integration or production database is used.
"""
from __future__ import annotations

import argparse
import json
import sqlite3
from pathlib import Path

from restoreset_cli.core import build_store, graph_report


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def state(values: list[int]) -> sqlite3.Connection:
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE account (id INTEGER PRIMARY KEY, amount INTEGER, revision INTEGER)")
    db.execute("INSERT INTO account VALUES (1, 100, 0)")
    for value in values:
        db.execute("UPDATE account SET amount=?, revision=revision+1 WHERE id=1", (value,))
    return db


def current(db: sqlite3.Connection) -> dict:
    amount, revision = db.execute("SELECT amount, revision FROM account WHERE id=1").fetchone()
    return {"amount": amount, "revision": revision}


def run(output: Path) -> dict:
    output.mkdir(parents=True, exist_ok=False)
    checks = []
    with state([0, 25]) as db:
        before = current(db)
        db.execute("UPDATE account SET amount=100, revision=revision+1 WHERE id=1")
        after = current(db)
        require(before["amount"] == 25 and after["amount"] == 100, "naive overwrite not observed")
        checks.append({"case": "unconditional_inverse", "history": ["initial 100", "agent writes 0", "human writes 25"],
                       "before_inverse": before, "after_inverse": after, "finding": "inverse overwrote a later human edit"})
    with state([0, 25, 0]) as db:
        before = current(db)
        changed = db.execute("UPDATE account SET amount=100, revision=revision+1 WHERE id=1 AND amount=0").rowcount
        require(changed == 1 and before["revision"] == 3 and current(db)["amount"] == 100, "ABA counterexample not observed")
        checks.append({"case": "same_value_guard_ABA", "history": ["initial 100", "agent writes 0", "human writes 25", "human writes 0"],
                       "before_inverse": before, "after_inverse": current(db), "finding": "equal current value did not establish absence of later edits"})
    with state([0, 25, 0]) as db:
        before = current(db)
        changed = db.execute("UPDATE account SET amount=100, revision=revision+1 WHERE id=1 AND revision=1").rowcount
        require(changed == 0 and current(db) == before, "revision guard did not refuse changed history")
        checks.append({"case": "revision_guard_refuses_intervening_edits", "changed_rows": changed,
                       "remaining": current(db), "finding": "refusal preserved current state; it did not compute a safe compensation"})
    with state([0]) as db:
        changed = db.execute("UPDATE account SET amount=100, revision=revision+1 WHERE id=1 AND revision=1").rowcount
        require(changed == 1 and current(db)["amount"] == 100, "positive control failed")
        checks.append({"case": "single_write_positive_control", "changed_rows": changed,
                       "remaining": current(db), "finding": "revision guard permits this isolated known inverse; no general rollback guarantee"})
    histories = [
        {"events": [{"actor": "agent", "value": 50}], "required_decision_under_test": "undo agent write"},
        {"events": [{"actor": "agent", "value": 0}, {"actor": "human", "value": 50}],
         "required_decision_under_test": "preserve later human assignment"},
    ]
    observations = []
    for history in histories:
        with state([e["value"] for e in history["events"]]) as db:
            observations.append({"before_amount": 100, "after_amount": current(db)["amount"]})
    require(observations[0] == observations[1], "histories did not yield identical observations")
    nodes = [{"id": "bundle", "expected": "", "observed": "", "known": True, "source": "synthetic recovery set"},
             {"id": "account", "expected": "", "observed": "", "known": True, "source": "synthetic account scope"},
             {"id": "amount", "expected": "100", "observed": "50", "known": True, "source": "before/after amount only; actor and revision absent"}]
    store = output / "observations.rl"
    build_store(store, nodes, [("bundle", "account"), ("account", "amount")])
    report = graph_report(store, "account")
    require(report["status"] == "contradicted", "Relate did not compute the supplied mismatch")
    checks.append({"case": "indistinguishable_snapshot_histories", "histories": histories, "identical_observations": observations,
                   "same_supplied_graph_report": report,
                   "finding": "identical supplied graph observations cannot distinguish the two required decisions"})
    result = {"date": "2026-12-10", "scope": "Synthetic SQLite values and actual Relate observations; no live agent or production rollback",
              "checks": checks, "assertions": "passed",
              "verdict": "The current observation graph is insufficient for general selective undo. Do not ship automatic rollback from this evidence.",
              "limits": "Five constructed checks are counterexamples and a control, not workload coverage, latency measurements or an evaluation of any vendor's implementation."}
    (output / "results.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="new directory; existing output is refused")
    args = parser.parse_args()
    result = run(args.output)
    print(json.dumps({"assertions": result["assertions"], "checks": len(result["checks"]), "verdict": result["verdict"]}, indent=2))


if __name__ == "__main__":
    main()
