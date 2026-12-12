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
spec=importlib.util.spec_from_file_location('readme_evidence',ROOT/'scripts/generate_readme.py')
readme_evidence=importlib.util.module_from_spec(spec);spec.loader.exec_module(readme_evidence)


class ComparisonTests(unittest.TestCase):
    def test_matrix_and_readme_match_raw_commands(self):
        matrix=comparison.generate_matrix(ROOT/'experiments/comparison/runs/v0.1.0')
        self.assertIn('| missing_thumbnail | compatible / 0 | 0 | 0 / 1 / 0 | 1 | 0 |',matrix)
        measured=(ROOT/'docs/MEASUREMENTS.md').read_text()
        captured=measured.split('<!-- restoreset:raw-comparison:start -->\n')[1].split('\n<!-- restoreset:raw-comparison:end -->')[0]
        self.assertEqual(captured,matrix)
        for path, generated in readme_evidence.render_targets().items():
            self.assertEqual(path.read_text(),generated)

    def test_evidence_generation_preserves_prose_but_corrects_changed_results(self):
        source='A new explanation.\n<!-- restoreset:demo:start -->\nstale result\n<!-- restoreset:demo:end -->\nEnd.\n'
        rendered=readme_evidence.replace_block(source,'demo','12 documents | 9 match | 3 fail')
        self.assertTrue(rendered.startswith('A new explanation.\n'))
        self.assertTrue(rendered.endswith('\nEnd.\n'))
        self.assertNotIn('stale result',rendered)
        for broken in ('no markers',source+source,source.replace('demo:start','demo:end',1)):
            with self.assertRaises(ValueError):
                readme_evidence.replace_block(broken,'demo','result')

    def test_human_verdicts_follow_captured_exits_and_logs(self):
        with tempfile.TemporaryDirectory() as directory:
            copy=Path(directory)/'raw'
            shutil.copytree(ROOT/'experiments/comparison/runs/v0.1.0',copy)
            original=readme_evidence.human_matrix(copy)
            self.assertIn('| Missing thumbnail | Missed thumbnail | Caught missing thumbnail | Caught missing file | Repository intact |',original)
            record=copy/'missing_thumbnail/restic-check.command.json'
            data=json.loads(record.read_text());data['exit_code']=1;record.write_text(json.dumps(data))
            self.assertIn('| Missing thumbnail | Missed thumbnail | Caught missing thumbnail | Caught missing file | Repository check failed |',readme_evidence.human_matrix(copy))
            (copy/'missing_thumbnail/paperless.stdout.txt').write_text('')
            (copy/'missing_thumbnail/paperless.stderr.txt').write_text('')
            self.assertIn('| Missing thumbnail | Missed thumbnail | Clean |',readme_evidence.human_matrix(copy))
            (copy/'missing_thumbnail/paperless.stderr.txt').write_text('[ERROR] Some unrelated diagnostic\n')
            self.assertIn('| Missing thumbnail | Missed thumbnail | Reported other diagnostic |',readme_evidence.human_matrix(copy))
            finding=copy/'old_db_old_media/restoreset-findings.json'
            data=json.loads(finding.read_text());data['status']='unknown';finding.write_text(json.dumps(data))
            self.assertIn('| Old DB + old media | Unknown references |',readme_evidence.human_matrix(copy))

    def test_inconsistent_raw_finding_is_not_rendered_as_a_new_claim(self):
        with tempfile.TemporaryDirectory() as directory:
            copy=Path(directory)/'raw'
            shutil.copytree(ROOT/'experiments/comparison/runs/v0.1.0',copy)
            path=copy/'corrupt_original/restoreset-findings.json'
            data=json.loads(path.read_text());data['status']='compatible';path.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError,'raw RestoreSet outputs disagree'):
                comparison.generate_matrix(copy)
