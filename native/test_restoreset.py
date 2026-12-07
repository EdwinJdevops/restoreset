import tempfile
import unittest
from pathlib import Path

import relate

from restoreset import (baseline_report, build_store, fixture, graph_report,
                        object_path, read_model, run_experiment, validate_model)


class RecoveryExperiment(unittest.TestCase):
    def test_persisted_graph_matches_application_failures_and_baseline(self):
        with tempfile.TemporaryDirectory() as tmp:
            reports = run_experiment(Path(tmp) / "run")
        expected = {"compatible": ("compatible", True), "wrong_blob": ("contradicted", False),
                    "missing_blob": ("contradicted", False), "unknown_inventory": ("unknown", True),
                    "wrong_schema": ("contradicted", False)}
        for case, (status, works) in expected.items():
            with self.subTest(case=case):
                self.assertEqual(reports[case]["status"], status)
                self.assertEqual(reports[case]["application_read"]["works"], works)
                self.assertTrue(reports[case]["baseline_agrees"])
        blob = reports["wrong_blob"]["checks"][1]
        self.assertEqual(blob["witness"], ["bundle", "database", "document:1:invoice.txt"])

    def test_change_dependency_changes_which_conflict_is_reachable(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp) / "bundle"
            fixture(directory, "wrong_blob")
            nodes, edges = read_model(directory)
            # Keep the faulty artifact connected, but move it behind a new intermediate dependency.
            nodes.append(dict(id="manifest", expected="v1", observed="v1", known=True, source="test"))
            edges.remove(("database", "document:1:invoice.txt"))
            edges.extend([("database", "manifest"), ("manifest", "document:1:invoice.txt")])
            store = Path(tmp) / "mutated.rl"
            build_store(store, nodes, edges)
            report = graph_report(store)
            self.assertEqual(report["status"], "contradicted")
            check = next(r for r in report["checks"] if r["id"].startswith("document:"))
            self.assertEqual(check["witness"], ["bundle", "database", "manifest", "document:1:invoice.txt"])
            self.assertEqual(report["checks"], baseline_report(nodes, edges))

    def test_no_empty_or_disconnected_success(self):
        root = dict(id="bundle", expected="", observed="", known=True, source="test")
        with self.assertRaises(ValueError):
            validate_model([root], [])
        with self.assertRaises(ValueError):
            validate_model([root, {**root, "id": "orphan"}], [])

    def test_persisted_missing_edge_does_not_become_compatible(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp) / "bundle"
            fixture(directory, "wrong_blob")
            nodes, edges = read_model(directory)
            store = Path(tmp) / "incomplete.rl"
            build_store(store, nodes, edges)
            with relate.connect(str(store)) as db:
                db.execute("MATCH (:Artifact {id:'database'})-[r:REQUIRES]->() DELETE r")
            with self.assertRaises(ValueError):
                graph_report(store)

    def test_cycles_and_depth_overflow_are_rejected(self):
        nodes = [dict(id="bundle" if i == 0 else str(i), expected="x", observed="x", known=True, source="test") for i in range(18)]
        edges = [(nodes[i]["id"], nodes[i + 1]["id"]) for i in range(17)]
        with self.assertRaises(ValueError):
            validate_model(nodes, edges)
        with self.assertRaises(ValueError):
            validate_model(nodes[:2], [("bundle", "1"), ("1", "bundle")])

    def test_traversal_and_symlinks_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            (directory / "objects").mkdir()
            for name in ("../escape", "/absolute", "a/b", "a\\b", ".", ""):
                with self.subTest(name=name), self.assertRaises(ValueError):
                    object_path(directory, name)
            (directory / "objects" / "link").symlink_to(directory / "elsewhere")
            with self.assertRaises(ValueError):
                object_path(directory, "link")


if __name__ == "__main__":
    unittest.main()
