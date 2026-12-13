"""Verify byte-limit rejection before emitting partial scan evidence."""
from pathlib import Path
import tempfile
import unittest

from restoreset_cli.collector import scan
from restoreset_cli.files import MAX_FILE, regular_hashes
from restoreset_cli.inventory import Limits, inventory


class ByteBudgetTests(unittest.TestCase):
    def test_sparse_file_over_64_mib_is_rejected_before_scan_output(self):
        import importlib.util
        root = Path(__file__).resolve().parents[1]
        spec = importlib.util.spec_from_file_location('scale', root / 'experiments/scale/run.py')
        scale = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(scale)
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary)
            database, originals, _ = scale.prepare(state / 'input', 4)
            oversized = originals / 'document-0001.txt'
            with oversized.open('wb') as handle:
                handle.truncate(MAX_FILE)
            self.assertEqual(regular_hashes(oversized)[2], MAX_FILE)
            with oversized.open('wb') as handle:
                handle.truncate(MAX_FILE + 1)
            with self.assertRaisesRegex(ValueError, '64 MiB'):
                regular_hashes(oversized)
            output = state / 'evidence'
            with self.assertRaisesRegex(ValueError, 'byte budget'):
                scan(database, originals, output)
            self.assertFalse(output.exists())

    def test_shared_inventory_budget_accounts_for_previous_roots(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / 'file').write_bytes(b'12345678')
            limits = Limits(max_file=8, max_total=16)
            _, total = inventory(root, limits, 8)
            self.assertEqual(total, 16)
            with self.assertRaisesRegex(ValueError, 'byte budget'):
                inventory(root, limits, 9)
