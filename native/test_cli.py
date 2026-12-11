"""CLI contracts: persisted example, exit codes, no-clobber and HTML escaping."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
from restoreset_cli.cli import demo, main
from restoreset_cli.core import build_store
from restoreset_cli.report import html_report


class TerminalContractTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def command(self, args):
        out, error = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(error):
            code = main(args)
        return code, out.getvalue(), error.getvalue()

    def test_demo_is_persistent_and_inspect_json_has_pipeline_status(self):
        output = self.root / "example"
        self.assertEqual(self.command(["demo", "--output", str(output)])[0], 0)
        code, stdout, error = self.command(["inspect", str(output / "evidence.rl"), "--format", "json"])
        self.assertEqual(code, 1)
        self.assertEqual(error, "")
        self.assertEqual(json.loads(stdout)["status"], "contradicted")
        self.assertIn("documents_document", stdout)
        self.assertTrue((output / "report.html").is_file())

    def test_existing_reports_and_example_directories_are_not_overwritten(self):
        output = self.root / "example"
        demo(output)
        self.assertEqual(self.command(["demo", "--output", str(output)])[0], 2)
        report = self.root / "keep.txt"
        report.write_text("keep this")
        code, _, _ = self.command(["inspect", str(output / "evidence.rl"), "--output", str(report)])
        self.assertEqual(code, 2)
        self.assertEqual(report.read_text(), "keep this")

    def test_missing_and_all_structural_stores_do_not_pass(self):
        self.assertEqual(self.command(["inspect", str(self.root / "missing.rl")])[0], 2)
        store = self.root / "empty.rl"
        nodes = [dict(id=id, expected="", observed="", known=True, source="structural")
                 for id in ("bundle", "paperless", "metadata")]
        build_store(store, nodes, [("bundle", "paperless"), ("paperless", "metadata")])
        self.assertEqual(self.command(["inspect", str(store)])[0], 2)

    def test_offline_html_escapes_supplied_source_text(self):
        report = demo(self.root / "example")
        report["checks"][-1]["source"] = '<script>alert("source")</script>'
        rendered = html_report(report, '<img src=x onerror="bad">')
        self.assertNotIn("<script>", rendered)
        self.assertNotIn("<img ", rendered)
        self.assertIn("&lt;script&gt;", rendered)
        self.assertIn("Content-Security-Policy", rendered)


if __name__ == "__main__":
    unittest.main()

class Release111Tests(unittest.TestCase):
    setUp = TerminalContractTests.setUp
    command = TerminalContractTests.command
    def test_demo_twelve_actual_documents_and_failure_labels(self):
        output=self.root/'twelve'
        report=demo(output)
        checks=[c for c in report['checks'] if c['expected']]
        self.assertEqual(len(checks),12)
        self.assertEqual(sum(c['status']=='compatible' for c in checks),9)
        self.assertEqual(set(report['failure_classes'].values()),{'missing','byte-flipped','truncated'})
        before=(output/'backups/2026-12-11/originals/document-11.txt').read_bytes()
        after=(output/'originals/document-11.txt').read_bytes()
        self.assertEqual(sum((a^b).bit_count() for a,b in zip(before,after)),1)
        self.assertEqual(len((output/'originals/document-12.txt').read_bytes()),len(before)//2)
        self.assertFalse((output/'originals/document-10.txt').exists())
        code,stdout,error=self.command(['inspect',str(output/'evidence.rl')])
        self.assertEqual(code,1)
        for line in ['Scope: 12 checks, stored MD5 vs actual file, read-only.','12 documents | 9 match | 3 fail','missing','byte-flipped','truncated']:
            self.assertIn(line,stdout)
        self.assertEqual(error,'')
        manifest=json.loads((output/'manifest.json').read_text())
        self.assertEqual(len(manifest['matching_copies']),3)
        import hashlib
        for item in manifest['matching_copies']:
            copy=item['selected'];content=(output/copy['backup']/copy['path']).read_bytes()
            self.assertEqual(hashlib.md5(content).hexdigest(),copy['md5'])
            self.assertEqual(hashlib.sha256(content).hexdigest(),copy['sha256'])

    def test_missing_ssh_keygen_has_one_line_hint_for_each_command(self):
        with patch('restoreset_cli.certificates.shutil.which',return_value=None):
            commands=[['certify','--evidence','e','--key','k','--identity','i','--allowed-signers','a','--output','c'],['verify-cert','c','--evidence','e','--allowed-signers','a'],['verify-ledger','c','--allowed-signers','a','--expected-head','0'*64]]
            for args in commands:
                code,out,error=self.command(args)
                self.assertEqual(code,2);self.assertEqual(out,'')
                self.assertEqual(len(error.strip().splitlines()),1)
                self.assertIn('install OpenSSH client',error)

    def test_sha256_inspection_does_not_claim_md5(self):
        from restoreset_cli.report import text_report
        report={'status':'compatible','checks':[{'id':'sha256','expected':'a'*64,'observed':'a'*64,'known':True,'status':'compatible','source':'snapshot.sqlite','witness':['bundle','sha256']}]}
        self.assertIn('stored requirements vs observations',text_report(report,'bundle'))
        self.assertNotIn('stored MD5',text_report(report,'bundle'))
        from restoreset_cli.report import render
        self.assertNotIn('stored MD5',render(report,'bundle','json'))
