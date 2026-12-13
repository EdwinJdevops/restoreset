"""Verify experiment copy preflight without mutating backup inputs."""
import hashlib
import importlib.util
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('recovery_drill', ROOT / 'experiments/recovery_drill/run.py')
drill = importlib.util.module_from_spec(spec)
spec.loader.exec_module(drill)


class RecoveryDrillTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.backup, self.stage = self.root / 'backup', self.root / 'stage'
        self.backup.mkdir()
        self.stage.mkdir()
        self.destinations, self.expected, self.rows = {}, {}, []
        for number in (1, 2):
            data = f'known original {number}'.encode()
            name, key = f'{number}.txt', f'document:{number}'
            (self.backup / name).write_bytes(data)
            (self.stage / name).write_bytes(b'bad')
            sha = hashlib.sha256(data).hexdigest()
            self.destinations[key], self.expected[key] = name, sha
            self.rows.append({'document': key, 'status': 'candidate', 'selected': {'backup': str(self.backup), 'path': name, 'sha256': sha}})
        self.plan = {'plan': self.rows}

    def apply(self):
        return drill.apply_candidates(self.plan, self.destinations, self.expected, self.stage, [self.backup])

    def test_complete_plan_repairs_only_staging(self):
        before = drill.hashes(self.backup)
        self.assertEqual(len(self.apply()), 2)
        self.assertEqual(drill.hashes(self.stage), before)
        self.assertEqual(drill.hashes(self.backup), before)

    def test_later_missing_candidate_prevents_all_writes(self):
        self.rows[1].update(status='not_found', selected=None)
        before = drill.hashes(self.stage)
        with self.assertRaisesRegex(ValueError, 'zero copies'):
            self.apply()
        self.assertEqual(drill.hashes(self.stage), before)

    def test_source_digest_disagreement_prevents_all_writes(self):
        (self.backup / '2.txt').write_bytes(b'changed after planning')
        before = drill.hashes(self.stage)
        with self.assertRaisesRegex(ValueError, 'source digest'):
            self.apply()
        self.assertEqual(drill.hashes(self.stage), before)

    def test_wrong_root_traversal_and_symlink_are_refused(self):
        before = drill.hashes(self.stage)
        self.rows[0]['selected']['backup'] = str(self.root)
        with self.assertRaisesRegex(ValueError, 'outside'):
            self.apply()
        self.rows[0]['selected']['backup'] = str(self.backup)
        for path in ('../escape', '/escape', 'double//slash'):
            self.rows[0]['selected']['path'] = path
            with self.assertRaises(ValueError):
                self.apply()
        self.rows[0]['selected']['path'] = 'link'
        (self.backup / 'link').symlink_to(self.backup / '1.txt')
        with self.assertRaisesRegex(ValueError, 'symlink'):
            self.apply()
        self.assertEqual(drill.hashes(self.stage), before)

    def test_destination_cannot_escape_or_alias_backup(self):
        self.destinations['document:1'] = '../outside'
        with self.assertRaises(ValueError):
            self.apply()
        with self.assertRaisesRegex(ValueError, 'outside backup'):
            drill.apply_candidates(self.plan, self.destinations, self.expected, self.backup, [self.backup])

    def test_duplicate_or_incomplete_document_sets_are_refused(self):
        self.rows[1]['document'] = 'document:1'
        with self.assertRaises(ValueError):
            self.apply()
        self.rows.pop()
        with self.assertRaisesRegex(ValueError, 'cover all'):
            self.apply()
