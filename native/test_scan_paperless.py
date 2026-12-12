"""Boundary and persistence checks for the supported frozen Paperless schema."""
import hashlib
import sqlite3
import tempfile
import unittest
from pathlib import Path

from scan_paperless import MAX_DOCUMENTS, collect, scan
from restoreset import graph_report


class PaperlessScannerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.originals = self.root / "originals"
        self.originals.mkdir()
        self.database = self.root / "db.sqlite3"
        content = b"document A\n"
        (self.originals / "a.txt").write_bytes(content)
        with sqlite3.connect(self.database) as db:
            db.execute("CREATE TABLE documents_document (id INTEGER PRIMARY KEY, filename TEXT, checksum TEXT, "
                       "storage_type TEXT, deleted_at TEXT)")
            db.execute("INSERT INTO documents_document VALUES (1, ?, ?, 'unencrypted', NULL)",
                       ("a.txt", hashlib.md5(content).hexdigest()))

    def update(self, field, value):
        self.assertIn(field, {"filename", "checksum", "storage_type", "deleted_at"})
        with sqlite3.connect(self.database) as db:
            db.execute(f"UPDATE documents_document SET {field}=? WHERE id=1", (value,))

    def test_persisted_report_matches_bytes_and_does_not_modify_inputs(self):
        before = self.database.read_bytes()
        out = self.root / "evidence"
        self.assertEqual(scan(self.database, self.originals, out)["status"], "compatible")
        self.assertEqual(graph_report(out / "evidence.rl", "paperless")["status"], "compatible")
        self.assertEqual(self.database.read_bytes(), before)
        self.assertEqual((self.originals / "a.txt").read_bytes(), b"document A\n")
        with self.assertRaises(FileExistsError):
            scan(self.database, self.originals, out)

    def test_missing_and_corrupted_originals_are_conflicts(self):
        (self.originals / "a.txt").unlink()
        self.assertEqual(scan(self.database, self.originals, self.root / "missing")["status"], "contradicted")
        (self.originals / "a.txt").write_bytes(b"wrong bytes")
        self.assertEqual(scan(self.database, self.originals, self.root / "corrupt")["status"], "contradicted")

    def test_output_inside_frozen_originals_is_rejected(self):
        output=self.originals/'evidence'
        with self.assertRaisesRegex(ValueError,'outside'):
            scan(self.database,self.originals,output)
        self.assertFalse(output.exists())

    def test_traversal_and_symlink_are_rejected(self):
        self.update("filename", "../outside.txt")
        with self.assertRaisesRegex(ValueError, "traversal"):
            collect(self.database, self.originals)
        self.update("filename", "link.txt")
        (self.originals / "link.txt").symlink_to(self.originals / "a.txt")
        with self.assertRaisesRegex(ValueError, "symlink"):
            collect(self.database, self.originals)

    def test_live_sidecars_and_unsupported_storage_do_not_produce_pass(self):
        sidecar = Path(str(self.database) + "-wal")
        sidecar.touch()
        with self.assertRaisesRegex(ValueError, "sidecars"):
            collect(self.database, self.originals)
        sidecar.unlink()
        self.update("storage_type", "gpg")
        with self.assertRaisesRegex(ValueError, "unencrypted"):
            collect(self.database, self.originals)

    def test_empty_scope_and_oversized_scope_are_rejected(self):
        self.update("deleted_at", "2026-12-07")
        with self.assertRaisesRegex(ValueError, "1–124"):
            collect(self.database, self.originals)
        with sqlite3.connect(self.database) as db:
            for pk in range(2, MAX_DOCUMENTS + 3):
                db.execute("INSERT INTO documents_document VALUES (?, 'a.txt', ?, 'unencrypted', NULL)",
                           (pk, hashlib.md5(b"document A\n").hexdigest()))
        with self.assertRaisesRegex(ValueError, "1–124"):
            collect(self.database, self.originals)


if __name__ == "__main__":
    unittest.main()
