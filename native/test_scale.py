"""Native profile correctness and signing at the admitted document limit."""
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from restoreset_cli.collector import collect,scan
from restoreset_cli.evidence import read_evidence
from restoreset_cli.locate import locate
from restoreset_cli.certificates import certify,verify_cert

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('scale_input',ROOT/'experiments/scale/run.py');scale_input=importlib.util.module_from_spec(spec);spec.loader.exec_module(scale_input)

class ScaleTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name)

    def test_1024_roundtrip_locate_and_standard_rejection(self):
        db,originals,backup=scale_input.prepare(self.root/'input',1024);before=scale_input.hashes(self.root/'input')
        with self.assertRaisesRegex(ValueError,'1–124'):collect(db,originals)
        output=self.root/'evidence';report=scan(db,originals,output,'large');manifest,reopened,_=read_evidence(output)
        self.assertEqual(report['checks'],reopened['checks']);self.assertEqual(len([r for r in report['checks'] if r['expected']]),1024)
        self.assertEqual(sum(r['status']=='contradicted' for r in report['checks']),3)
        plan=locate(output,[backup]);self.assertEqual(len(plan['plan']),3);self.assertTrue(all(r['status']=='candidate' for r in plan['plan']))
        self.assertEqual(before,scale_input.hashes(self.root/'input'))
        manifest['evidence_profile']='standard';(output/'manifest.json').write_text(json.dumps(manifest))
        with self.assertRaisesRegex(ValueError,'budgets'):read_evidence(output)

    def test_1025_rejected_without_partial_evidence(self):
        db,originals,_=scale_input.prepare(self.root/'input',1025);output=self.root/'evidence'
        with self.assertRaisesRegex(ValueError,'1–1024'):scan(db,originals,output,'large')
        self.assertFalse(output.exists())

    @unittest.skipUnless(shutil.which('ssh-keygen'),'OpenSSH client required')
    def test_large_certificate_binds_all_documents(self):
        db,originals,_=scale_input.prepare(self.root/'input',1024);output=self.root/'evidence';scan(db,originals,output,'large')
        key=self.root/'key';subprocess.run(['ssh-keygen','-q','-t','ed25519','-N','','-f',str(key)],check=True,capture_output=True)
        allowed=self.root/'allowed';allowed.write_text('operator '+Path(str(key)+'.pub').read_text());cert=self.root/'cert.json'
        certify(output,key,'operator',allowed,cert);self.assertTrue(verify_cert(cert,allowed,output)['verified'])
        self.assertEqual(len([r for r in json.loads(cert.read_text())['payload']['result']['checks'] if r['expected']]),1024)
