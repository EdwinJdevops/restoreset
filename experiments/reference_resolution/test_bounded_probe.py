"""Input and information boundaries for the research-only reconciler."""
from dataclasses import replace
import hashlib
import os
from pathlib import Path
import sqlite3
import json
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import bounded_probe as probe
import restoreset_cli.inventory as inventory_module

# Published 128-byte collision pair; factual test vectors, not executables.
# Source: https://www.mscs.dal.ca/~selinger/md5collision/ (retrieved 2026-12-11).
COLLISION_A = bytes.fromhex('''
d131dd02c5e6eec4693d9a0698aff95c2fcab58712467eab4004583eb8fb7f89
55ad340609f4b30283e488832571415a085125e8f7cdc99fd91dbdf280373c5b
d8823e3156348f5bae6dacd436c919c6dd53e2b487da03fd02396306d248cda0
e99f33420f577ee8ce54b67080a80d1ec69821bcb6a8839396f9652b6ff72a70''')
COLLISION_B = bytes.fromhex('''
d131dd02c5e6eec4693d9a0698aff95c2fcab50712467eab4004583eb8fb7f89
55ad340609f4b30283e4888325f1415a085125e8f7cdc99fd91dbd7280373c5b
d8823e3156348f5bae6dacd436c919c6dd53e23487da03fd02396306d248cda0
e99f33420f577ee8ce54b67080280d1ec69821bcb6a8839396f965ab6ff72a70''')


class ReferenceBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.originals = self.root / "originals"
        self.originals.mkdir()
        self.database = self.root / "db.sqlite3"
        with sqlite3.connect(self.database) as db:
            db.execute("CREATE TABLE documents_document (id INTEGER PRIMARY KEY, filename TEXT, checksum TEXT, storage_type TEXT, deleted_at TEXT)")
        self.add(1, "expected.txt", b"original\n")

    def add(self, pk, filename, content):
        with sqlite3.connect(self.database) as db:
            db.execute("INSERT INTO documents_document VALUES (?, ?, ?, 'unencrypted', NULL)",
                       (pk, filename, hashlib.md5(content).hexdigest()))

    def run_probe(self, limits=probe.Limits()):
        return probe.reconcile(self.database, self.originals, limits)

    def test_renamed_and_unlocated_are_distinct_and_inputs_unchanged(self):
        (self.originals / "renamed.txt").write_bytes(b"original\n")
        self.add(2, "not-here.txt", b"another\n")
        before = self.database.read_bytes()
        result = self.run_probe()
        first, second = result["findings"]
        self.assertEqual(first["reference_status"], "absent_at_reference")
        self.assertEqual(first["candidates"][0]["path"], "renamed.txt")
        self.assertEqual(second["resolution"], "no_candidate_in_scanned_originals")
        self.assertEqual(self.database.read_bytes(), before)
        self.assertEqual((self.originals / "renamed.txt").read_bytes(), b"original\n")
        self.assertFalse(result["repair_authorized"])

    def test_identical_duplicate_paths_stay_ambiguous(self):
        for name in ("copy-a.txt", "copy-b.txt"):
            (self.originals / name).write_bytes(b"original\n")
        finding = self.run_probe()["findings"][0]
        self.assertEqual(finding["resolution"], "ambiguous_paths")
        self.assertEqual(len(finding["candidates"]), 2)
        self.assertFalse(finding["repair_authorized"])

    def test_real_md5_collision_is_content_ambiguity(self):
        self.assertNotEqual(COLLISION_A, COLLISION_B)
        self.assertEqual(hashlib.md5(COLLISION_A).hexdigest(), hashlib.md5(COLLISION_B).hexdigest())
        self.assertNotEqual(hashlib.sha256(COLLISION_A).hexdigest(), hashlib.sha256(COLLISION_B).hexdigest())
        self.add(2, "missing.bin", COLLISION_A)
        (self.originals / "a.bin").write_bytes(COLLISION_A)
        (self.originals / "b.bin").write_bytes(COLLISION_B)
        finding = self.run_probe()["findings"][1]
        self.assertEqual(finding["resolution"], "ambiguous_content")
        self.assertEqual(len(finding["candidates"]), 2)

    def test_single_colliding_candidate_does_not_establish_identity(self):
        self.add(2, "missing.bin", COLLISION_A)
        (self.originals / "wrong-but-colliding.bin").write_bytes(COLLISION_B)
        result = self.run_probe()
        self.assertEqual(result["findings"][1]["resolution"], "single_unverified_candidate")
        self.assertEqual(result["authenticity"], "not_established")
        self.assertFalse(result["repair_authorized"])

    def test_bad_expected_path_keeps_conflict_when_candidate_exists(self):
        (self.originals / "expected.txt").write_bytes(b"wrong\n")
        (self.originals / "other.txt").write_bytes(b"original\n")
        finding = self.run_probe()["findings"][0]
        self.assertEqual(finding["reference_status"], "wrong_bytes_at_reference")
        self.assertEqual(finding["resolution"], "single_unverified_candidate")

    def test_traversal_absolute_and_backslash_references_are_rejected(self):
        for name in ("../outside", "/etc/passwd", "a\\b"):
            with self.subTest(name=name), sqlite3.connect(self.database) as db:
                db.execute("UPDATE documents_document SET filename=?", (name,))
            with self.assertRaises(ValueError):
                self.run_probe()

    def test_noncanonical_reference_paths_are_rejected(self):
        for name in ("a//b", "a/", "a/./b"):
            with self.subTest(name=name):
                with sqlite3.connect(self.database) as db:
                    db.execute("UPDATE documents_document SET filename=?", (name,))
                with self.assertRaises(ValueError):
                    self.run_probe()

    def test_reference_to_a_directory_is_not_a_missing_file(self):
        (self.originals / "expected.txt").mkdir()
        with self.assertRaisesRegex(ValueError, "non-file"):
            self.run_probe()

    def test_inventory_symlinks_and_symlink_root_are_rejected(self):
        link = self.originals / "link"
        link.symlink_to(self.database)
        with self.assertRaisesRegex(ValueError, "symlink"):
            self.run_probe()
        link.unlink()
        root_link = self.root / "root-link"
        root_link.symlink_to(self.originals, target_is_directory=True)
        with self.assertRaises(ValueError):
            probe.reconcile(self.database, root_link)

    def test_fifo_stops_without_a_blocking_read(self):
        os.mkfifo(self.originals / "pipe")
        with self.assertRaisesRegex(ValueError, "special"):
            self.run_probe()

    def test_unreadable_inventory_is_not_reported_as_missing(self):
        path = self.originals / "locked.txt"
        path.write_bytes(b"original\n")
        path.chmod(0)
        self.addCleanup(path.chmod, 0o600)
        if os.geteuid() == 0:
            self.skipTest("root bypasses this permission boundary")
        with self.assertRaises(PermissionError):
            self.run_probe()

    def test_file_budget_boundary_and_excess(self):
        (self.originals / "one").write_bytes(b"one")
        self.run_probe(replace(probe.Limits(), max_files=1))
        (self.originals / "two").write_bytes(b"two")
        with self.assertRaisesRegex(ValueError, "file budget"):
            self.run_probe(replace(probe.Limits(), max_files=1))

    def test_byte_budget_boundary_and_excess(self):
        path = self.originals / "one"
        path.write_bytes(b"12345678")
        budget = self.database.stat().st_size + 8
        self.run_probe(replace(probe.Limits(), max_total=budget))
        path.write_bytes(b"123456789")
        with self.assertRaisesRegex(ValueError, "byte budget"):
            self.run_probe(replace(probe.Limits(), max_total=budget))

    def test_single_file_limit(self):
        path = self.originals / "large"
        budget = self.database.stat().st_size
        path.write_bytes(b"x" * budget)
        self.run_probe(replace(probe.Limits(), max_file=budget))
        path.write_bytes(b"x" * (budget + 1))
        with self.assertRaisesRegex(ValueError, "byte budget"):
            self.run_probe(replace(probe.Limits(), max_file=budget))

    def test_depth_and_entry_budgets(self):
        nested = self.originals / "a" / "b"
        nested.mkdir(parents=True)
        (nested / "file").write_bytes(b"original\n")
        with self.assertRaisesRegex(ValueError, "depth"):
            self.run_probe(replace(probe.Limits(), max_depth=2))
        with self.assertRaisesRegex(ValueError, "entry budget"):
            self.run_probe(replace(probe.Limits(), max_entries=2))

    def test_live_and_unsupported_metadata_stop_collection(self):
        sidecar = Path(str(self.database) + "-wal")
        sidecar.touch()
        with self.assertRaisesRegex(ValueError, "sidecars"):
            self.run_probe()
        sidecar.unlink()
        with sqlite3.connect(self.database) as db:
            db.execute("UPDATE documents_document SET storage_type='gpg'")
        with self.assertRaisesRegex(ValueError, "storage"):
            self.run_probe()

    def test_empty_and_oversized_document_scopes_do_not_succeed(self):
        self.add(2, "other.txt", b"other")
        with self.assertRaisesRegex(ValueError, "document budget"):
            self.run_probe(replace(probe.Limits(), max_documents=1))
        with sqlite3.connect(self.database) as db:
            db.execute("DELETE FROM documents_document")
        with self.assertRaisesRegex(ValueError, "empty scope"):
            self.run_probe()

    def test_research_command_errors_no_clobber_and_output_separation(self):
        (self.originals / "renamed.txt").write_bytes(b"original\n")
        output = self.root / "report.json"
        def invoke(target, database=self.database):
            return subprocess.run([sys.executable, str(Path(probe.__file__)), "--database", str(database),
                                   "--originals", str(self.originals), "--output", str(target)],
                                  cwd=self.root, capture_output=True, text=True, timeout=10)
        self.assertEqual(invoke(output).returncode, 0)
        before = output.read_bytes()
        self.assertFalse(json.loads(before)["repair_authorized"])
        self.assertEqual(invoke(output).returncode, 2)
        self.assertEqual(output.read_bytes(), before)
        invalid = self.root / "invalid.json"
        self.assertEqual(invoke(invalid, self.root / "missing.sqlite3").returncode, 2)
        self.assertFalse(invalid.exists())
        inside = self.originals / "report.json"
        self.assertEqual(invoke(inside).returncode, 2)
        self.assertFalse(inside.exists())

    def test_mutation_during_other_file_read_is_detected(self):
        first, last = self.originals / "a.txt", self.originals / "z.txt"
        first.write_bytes(b"original\n")
        last.write_bytes(b"other\n")
        original_hashes = inventory_module.regular_hashes
        def change_first(path):
            result = original_hashes(path)
            if path == last:
                first.write_bytes(b"mutated!\n")
            return result
        with patch.object(inventory_module, "regular_hashes", side_effect=change_first):
            with self.assertRaisesRegex(ValueError, "changed during inventory"):
                self.run_probe()


if __name__ == "__main__":
    unittest.main()
