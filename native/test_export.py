"""Compatibility with actual unmodified Paperless exporter captures."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from restoreset_cli.exporter import collect_export,scan_export
from restoreset_cli.evidence import read_evidence
from restoreset_cli.cli import main

CAPTURE=Path(__file__).resolve().parents[1]/'experiments/export_compatibility/capture'

class ExportTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name);self.export=self.root/'export';shutil.copytree(CAPTURE/'flat',self.export)

    def documents(self):
        return [r for r in json.loads((self.export/'manifest.json').read_text()) if r['model']=='documents.document']

    def change_document(self,callback):
        path=self.export/'manifest.json';rows=json.loads(path.read_text())
        callback(next(r for r in rows if r['model']=='documents.document'));path.write_text(json.dumps(rows))

    def test_actual_flat_and_prefixed_exports_reopen_with_witnesses(self):
        for variant in ('flat','prefixed'):
            source=CAPTURE/variant;before={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in source.rglob('*') if p.is_file()}
            output=self.root/variant;report=scan_export(source,output);_,reopened,_=read_evidence(output)
            self.assertEqual(report['checks'],reopened['checks']);self.assertEqual(report['status'],'compatible')
            checks=[r for r in report['checks'] if r['expected']];self.assertEqual([r['id'] for r in checks],['document:1','document:2'])
            self.assertEqual(checks[0]['witness'],['paperless','database','document:1']);self.assertNotIn('orphan_inventory',report)
            self.assertEqual(before,{p:hashlib.sha256(p.read_bytes()).hexdigest() for p in source.rglob('*') if p.is_file()})

    def test_missing_and_changed_originals_are_conflicts(self):
        path=self.export/self.documents()[0]['__exported_file_name__'];path.unlink();before=(self.export/'manifest.json').read_bytes()
        self.assertEqual(scan_export(self.export,self.root/'missing')['status'],'contradicted')
        path.write_bytes(b'wrong bytes');self.assertEqual(scan_export(self.export,self.root/'changed')['status'],'contradicted')
        self.assertEqual((self.export/'manifest.json').read_bytes(),before);self.assertEqual(path.read_bytes(),b'wrong bytes')

    def test_wrong_version_and_split_manifest_are_rejected(self):
        metadata=self.export/'metadata.json';metadata.write_text(json.dumps({'version':'unverified-version'}))
        with self.assertRaisesRegex(ValueError,'2.20.15'):collect_export(self.export)
        metadata.write_text(json.dumps({'version':'2.20.15'}));(self.export/'manifest.json').write_text('[]')
        with self.assertRaisesRegex(ValueError,'split'):collect_export(self.export)

    def test_traversal_symlink_storage_and_duplicate_ids_are_rejected(self):
        original=(self.export/'manifest.json').read_bytes()
        for bad in ('../escape.txt','/absolute.txt','x/../escape.txt','double//slash.txt'):
            (self.export/'manifest.json').write_bytes(original);self.change_document(lambda r:r.update(__exported_file_name__=bad))
            with self.assertRaises(ValueError):collect_export(self.export)
        (self.export/'manifest.json').write_bytes(original);path=self.export/self.documents()[0]['__exported_file_name__'];path.unlink();path.symlink_to(self.root/'outside')
        with self.assertRaisesRegex(ValueError,'symlink'):collect_export(self.export)
        path.unlink();path.write_bytes(b'original');self.change_document(lambda r:r['fields'].update(storage_type='gpg'))
        with self.assertRaisesRegex(ValueError,'unencrypted'):collect_export(self.export)
        rows=json.loads(original);rows.append(next(r for r in rows if r['model']=='documents.document'));(self.export/'manifest.json').write_text(json.dumps(rows))
        with self.assertRaisesRegex(ValueError,'unique'):collect_export(self.export)

    def test_no_clobber_and_output_inside_export_are_rejected(self):
        with self.assertRaisesRegex(ValueError,'outside'):scan_export(self.export,self.export/'evidence')
        output=self.root/'keep';output.mkdir()
        with self.assertRaises(FileExistsError):scan_export(self.export,output)

    def test_profiles_are_explicit(self):
        from restoreset_cli.inventory import profile_limits
        self.assertEqual(profile_limits('standard').max_documents,124);self.assertEqual(profile_limits('large').max_documents,1024)
        with self.assertRaises(ValueError):collect_export(self.export,'unverified')

    def test_cli_matching_exit_zero_and_invalid_version_exit_two(self):
        out,error=io.StringIO(),io.StringIO()
        with contextlib.redirect_stdout(out),contextlib.redirect_stderr(error):
            code=main(['scan-export','--export',str(self.export),'--output',str(self.root/'ok')])
        self.assertEqual(code,0);self.assertIn('2 documents | 2 match | 0 fail',out.getvalue());self.assertEqual(error.getvalue(),'')
        (self.export/'metadata.json').write_text(json.dumps({'version':'wrong'}))
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            code=main(['scan-export','--export',str(self.export),'--output',str(self.root/'bad')])
        self.assertEqual(code,2);self.assertFalse((self.root/'bad').exists())
