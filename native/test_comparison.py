"""Raw-output matrix consistency, including a case RestoreSet does not detect."""
import importlib.util
import json
from pathlib import Path
import shutil
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('comparison',ROOT/'experiments/comparison/run.py')
comparison=importlib.util.module_from_spec(spec);spec.loader.exec_module(comparison)


class ComparisonTests(unittest.TestCase):
    def test_matrix_and_readme_match_raw_commands(self):
        matrix=comparison.generate_matrix(ROOT/'experiments/comparison/runs/v0.1.0')
        self.assertIn('| missing_thumbnail | compatible / 0 | 0 | 0 / 1 / 0 | 1 | 0 |',matrix)
        readme=(ROOT/'README.md').read_text()
        captured=readme.split('<!-- comparison:start -->\n')[1].split('\n<!-- comparison:end -->')[0]
        self.assertEqual(captured,matrix)

    def test_inconsistent_raw_finding_is_not_rendered_as_a_new_claim(self):
        with tempfile.TemporaryDirectory() as directory:
            copy=Path(directory)/'raw'
            shutil.copytree(ROOT/'experiments/comparison/runs/v0.1.0',copy)
            path=copy/'corrupt_original/restoreset-findings.json'
            data=json.loads(path.read_text());data['status']='compatible';path.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError,'raw RestoreSet outputs disagree'):
                comparison.generate_matrix(copy)
