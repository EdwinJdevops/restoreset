"""CLI contracts: persisted example, exit codes, no-clobber and HTML escaping."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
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
