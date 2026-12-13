"""Replay captured exports from four actual Paperless/backend combinations."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from restoreset_cli.certificates import certify, verify_cert
from restoreset_cli.evidence import read_evidence
from restoreset_cli.exporter import collect_export, scan_export
from restoreset_cli.locate import locate
from restoreset_cli.report import comparison_scope

CAPTURE = Path(__file__).resolve().parents[1] / 'experiments/export_compatibility/backends-2026-12-13'


class BackendExportTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)

    def export(self, label='3.6.0-postgresql-prefixed'):
        target = self.root / label
        shutil.copytree(CAPTURE / label, target)
        return target

    def test_eight_actual_exports_keep_version_digest_and_witness(self):
        results = json.loads((CAPTURE / 'results.json').read_text())
        self.assertEqual(len(results['exports']), 8)
        for cell in results['exports']:
            with self.subTest(export=cell['directory']):
                source = CAPTURE / cell['directory']
                for name, digest in cell['sha256'].items():
                    self.assertEqual(hashlib.sha256((source / name).read_bytes()).hexdigest(), digest)
                output = self.root / cell['directory']
                report = scan_export(source, output)
                manifest, reopened, _ = read_evidence(output)
                self.assertEqual(report['checks'], reopened['checks'])
                checks = [check for check in report['checks'] if check['expected']]
                self.assertEqual(len(checks), 4)
                self.assertEqual(manifest['checksum_algorithm'], cell['checksum_algorithm'])
                self.assertTrue(all(check['status'] == 'compatible' for check in checks))
                self.assertTrue(all(check['witness'] == ['paperless', 'database', check['id']] for check in checks))
                self.assertIn('SHA-256' if cell['version'] == '3.6.0' else 'MD5', comparison_scope(report))

    def test_sha256_copy_plan_matches_expected_digest_and_preserves_inputs(self):
        source = self.export()
        rows = json.loads((source / 'manifest.json').read_text())
        row = next(row for row in rows if row['model'] == 'documents.document')
        original = source / row['__exported_file_name__']
        content = original.read_bytes()
        original.unlink()
        evidence = self.root / 'evidence'
        scan_export(source, evidence)
        backup = self.root / 'backup'
        (backup / 'originals').mkdir(parents=True)
        (backup / 'backup.json').write_text('{"captured_at":"2026-12-13T00:00:00Z"}')
        candidate = backup / 'originals' / 'renamed.txt'
        candidate.write_bytes(content)
        plan = locate(evidence, [backup])
        selected = plan['plan'][0]['selected']
        self.assertEqual(selected['sha256'], row['fields']['checksum'])
        self.assertEqual(selected['path'], 'originals/renamed.txt')
        self.assertIn('supplied SHA-256', plan['plan'][0]['comparison_basis'])
        self.assertFalse(plan['repair_authorized'])
        self.assertEqual(candidate.read_bytes(), content)
        candidate.write_bytes(content + b'changed')
        self.assertEqual(locate(evidence, [backup])['plan'][0]['status'], 'not_found')
        candidate.unlink()
        self.assertEqual(locate(evidence, [backup])['plan'][0]['message'], 'no good copy found')

    def test_version_digest_confusion_is_rejected_without_partial_output(self):
        for label, length in (('3.6.0-postgresql-flat', 32), ('2.20.15-postgresql-flat', 64)):
            source = self.export(label)
            path = source / 'manifest.json'
            rows = json.loads(path.read_text())
            next(row for row in rows if row['model'] == 'documents.document')['fields']['checksum'] = 'a' * length
            path.write_text(json.dumps(rows))
            output = self.root / (label + '-evidence')
            with self.assertRaisesRegex(ValueError, 'stored'):
                scan_export(source, output)
            self.assertFalse(output.exists())

    def test_crypto_metadata_and_legacy_storage_in_v3_are_rejected(self):
        source = self.export()
        metadata = source / 'metadata.json'
        metadata.write_text('{"version":"3.6.0","crypto":{}}')
        with self.assertRaisesRegex(ValueError, 'encrypted'):
            collect_export(source)
        metadata.write_text('{"version":"3.6.0"}')
        manifest = source / 'manifest.json'
        rows = json.loads(manifest.read_text())
        next(row for row in rows if row['model'] == 'documents.document')['fields']['storage_type'] = 'unencrypted'
        manifest.write_text(json.dumps(rows))
        with self.assertRaisesRegex(ValueError, 'legacy storage_type'):
            collect_export(source)

    @unittest.skipUnless(shutil.which('ssh-keygen'), 'OpenSSH client required')
    def test_sha256_export_certificate_verifies_and_rejects_tampering(self):
        evidence = self.root / 'evidence'
        scan_export(CAPTURE / '3.6.0-postgresql-prefixed', evidence)
        key = self.root / 'key'
        subprocess.run(['ssh-keygen', '-q', '-t', 'ed25519', '-N', '', '-f', str(key)], check=True, capture_output=True)
        allowed = self.root / 'allowed'
        allowed.write_text('operator ' + Path(str(key) + '.pub').read_text())
        certificate = self.root / 'certificate.json'
        certify(evidence, key, 'operator', allowed, certificate)
        self.assertTrue(verify_cert(certificate, allowed, evidence)['verified'])
        document = json.loads(certificate.read_text())
        document['payload']['result']['checks'][0]['source'] = 'changed'
        certificate.write_text(json.dumps(document))
        with self.assertRaises(ValueError):
            verify_cert(certificate, allowed, evidence)
