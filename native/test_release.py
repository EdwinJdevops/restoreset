"""Orphans, read-only backup location and OpenSSH certificate tampering."""
import hashlib
import json
from pathlib import Path
import sqlite3
import shutil
import subprocess
import tempfile
import unittest

from restoreset_cli.collector import scan
from restoreset_cli.locate import locate
from restoreset_cli.certificates import certify, verify_cert, verify_ledger


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.originals = self.root / "originals"
        self.originals.mkdir()
        self.database = self.root / "db.sqlite3"
        self.content = b"expected original\n"
        with sqlite3.connect(self.database) as db:
            db.execute("CREATE TABLE documents_document (id INTEGER PRIMARY KEY, filename TEXT, checksum TEXT, storage_type TEXT, deleted_at TEXT)")
            db.execute("INSERT INTO documents_document VALUES (1, 'expected.txt', ?, 'unencrypted', NULL)", (hashlib.md5(self.content).hexdigest(),))
        self.evidence = self.root / "evidence"

    def backup(self, name, timestamp, content=None):
        root = self.root / name
        (root / "originals").mkdir(parents=True)
        (root / "backup.json").write_text(json.dumps({"captured_at": timestamp, "originals": "originals"}))
        if content is not None:
            (root / "originals/copy.txt").write_bytes(content)
        return root

    def test_orphan_inventory_and_soft_deleted_reference(self):
        (self.originals / "expected.txt").write_bytes(self.content)
        (self.originals / "orphan.txt").write_bytes(b"not referenced")
        (self.originals / "deleted.txt").write_bytes(b"still referenced by a deleted row")
        with sqlite3.connect(self.database) as db:
            db.execute("INSERT INTO documents_document VALUES (2, 'deleted.txt', ?, 'unencrypted', '2026-12-11')", (hashlib.md5(b"still referenced by a deleted row").hexdigest(),))
        report = scan(self.database, self.originals, self.evidence)
        self.assertEqual(report["status"], "compatible")
        self.assertEqual([row["path"] for row in report["orphan_inventory"]], ["orphan.txt"])
        self.assertEqual(json.loads((self.evidence / "findings.json").read_text())["orphan_inventory"], report["orphan_inventory"])

    def test_missing_original_selects_newest_matching_backup_without_writes(self):
        scan(self.database, self.originals, self.evidence)
        old = self.backup("old", "2026-12-01T00:00:00Z", self.content)
        new = self.backup("new", "2026-12-10T00:00:00Z", self.content)
        before = {str(p): p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        result = locate(self.evidence, [new, old])
        self.assertEqual(result["plan"][0]["selected"]["backup"], str(new))
        selected=result["plan"][0]["selected"]
        self.assertEqual((Path(selected["backup"])/selected["path"]).read_bytes(), self.content)
        self.assertFalse(result["repair_authorized"])
        self.assertEqual(before, {str(p): p.read_bytes() for p in self.root.rglob('*') if p.is_file()})

    def test_flipped_original_skips_newer_bad_copy(self):
        (self.originals / "expected.txt").write_bytes(b"flipped")
        scan(self.database, self.originals, self.evidence)
        good = self.backup("good", "2026-12-01T00:00:00Z", self.content)
        bad = self.backup("bad", "2026-12-11T00:00:00Z", b"bad copy")
        self.assertEqual(locate(self.evidence, [bad, good])["plan"][0]["selected"]["backup"], str(good))

    def test_absent_everywhere_prints_no_good_copy(self):
        scan(self.database, self.originals, self.evidence)
        empty = self.backup("empty", "2026-12-11T00:00:00Z")
        result = locate(self.evidence, [empty])
        self.assertEqual(result["plan"][0]["message"], "no good copy found")
        self.assertIsNone(result["plan"][0]["selected"])

    def test_dates_without_timezone_and_backup_symlink_are_rejected(self):
        scan(self.database, self.originals, self.evidence)
        bad = self.backup("undated", "2026-12-11", self.content)
        with self.assertRaises(ValueError): locate(self.evidence, [bad])
        link = self.root / "link"
        link.symlink_to(bad, target_is_directory=True)
        with self.assertRaises(ValueError): locate(self.evidence, [link])

    def key(self, name="signer"):
        path = self.root / name
        subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(path)], check=True, capture_output=True)
        return path

    def certificates(self):
        scan(self.database, self.originals, self.evidence)
        key = self.key()
        allowed = self.root / "allowed_signers"
        allowed.write_text("operator " + Path(str(key)+".pub").read_text())
        first, second = self.root / "1.json", self.root / "2.json"
        certify(self.evidence, key, "operator", allowed, first)
        head = certify(self.evidence, key, "operator", allowed, second, first)["certificate_sha256"]
        return key, allowed, first, second, head

    @unittest.skipUnless(shutil.which("ssh-keygen"), "OpenSSH client required for signature tests")
    def test_signed_cert_and_ledger_verify(self):
        _, allowed, first, second, head = self.certificates()
        self.assertTrue(verify_cert(second, allowed, self.evidence)["verified"])
        self.assertEqual(verify_ledger([first, second], allowed, head)["certificates"], 2)

    @unittest.skipUnless(shutil.which("ssh-keygen"), "OpenSSH client required for signature tests")
    def test_payload_signature_and_artifact_tampering_are_rejected(self):
        _, allowed, first, second, _ = self.certificates()
        value = json.loads(second.read_text())
        value["payload"]["result"]["status"] = "compatible"
        second.write_text(json.dumps(value))
        with self.assertRaises(ValueError): verify_cert(second, allowed, self.evidence)
        artifact = self.evidence / "findings.json"
        artifact.write_text(artifact.read_text()+"tampered")
        with self.assertRaisesRegex(ValueError, "artifact mismatch"): verify_cert(first, allowed, self.evidence)

    @unittest.skipUnless(shutil.which("ssh-keygen"), "OpenSSH client required for signature tests")
    def test_reordered_truncated_and_wrong_key_ledgers_fail(self):
        _, allowed, first, second, head = self.certificates()
        with self.assertRaises(ValueError): verify_ledger([second, first], allowed, head)
        with self.assertRaises(ValueError): verify_ledger([first], allowed, head)
        wrong = self.key("wrong")
        allowed.write_text("operator "+Path(str(wrong)+".pub").read_text())
        with self.assertRaises(ValueError): verify_ledger([first, second], allowed, head)

    @unittest.skipUnless(shutil.which("ssh-keygen"), "OpenSSH client required for signature tests")
    def test_predecessor_tamper_and_no_clobber(self):
        key, allowed, first, second, head = self.certificates()
        with self.assertRaises(FileExistsError): certify(self.evidence, key, "operator", allowed, second, first)
        original = first.read_bytes()
        first.write_bytes(original+b" ")
        with self.assertRaisesRegex(ValueError, "predecessor"): verify_ledger([first, second], allowed, head)

    @unittest.skipUnless(shutil.which("ssh-keygen"), "OpenSSH client required for signature tests")
    def test_signature_bytes_and_missing_intermediate_are_rejected(self):
        key, allowed, first, second, head = self.certificates()
        third = self.root / "3.json"
        last = certify(self.evidence, key, "operator", allowed, third, second)["certificate_sha256"]
        with self.assertRaises(ValueError): verify_ledger([first, third], allowed, last)
        import base64
        value = json.loads(second.read_text())
        signature = bytearray(base64.b64decode(value["signature"]))
        signature[len(signature)//2] ^= 1
        value["signature"] = base64.b64encode(signature).decode()
        second.write_text(json.dumps(value))
        with self.assertRaises(ValueError): verify_cert(second, allowed, self.evidence)

    def test_locate_rejects_tied_distinct_md5_content_and_stale_manifest(self):
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments/reference_resolution"))
        from test_bounded_probe import COLLISION_A, COLLISION_B
        with sqlite3.connect(self.database) as db:
            db.execute("UPDATE documents_document SET checksum=?", (hashlib.md5(COLLISION_A).hexdigest(),))
        scan(self.database, self.originals, self.evidence)
        a = self.backup("collision-a", "2026-12-10T00:00:00Z", COLLISION_A)
        b = self.backup("collision-b", "2026-12-10T00:00:00Z", COLLISION_B)
        result = locate(self.evidence, [a, b])
        self.assertEqual(result["plan"][0]["status"], "ambiguous")
        self.assertIsNone(result["plan"][0]["selected"])
        manifest = self.evidence / "manifest.json"
        data = json.loads(manifest.read_text());data["native_graph_sha256"] = "0"*64
        manifest.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, "graph hash"): locate(self.evidence, [a])
