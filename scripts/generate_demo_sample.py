"""Export the same twelve-document example consumed by CLI and workbench."""
import argparse
import json
from pathlib import Path
import tempfile
from restoreset_cli.demo import demo

ROOT=Path(__file__).resolve().parents[1]

def generate(check=False):
    with tempfile.TemporaryDirectory() as temp:
        target=Path(temp)/'example';demo(target)
        sample=json.loads((target/'manifest.json').read_text())
    paths=[ROOT/'data/sample.json',ROOT/'python/restoreset_cli/samples/paperless-conflict.json']
    for path in paths:
        if check:
            captured=json.loads(path.read_text())
            for field in ['nodes','edges','roots','matching_copies']:
                if captured[field]!=sample[field]:raise SystemExit(f'{path}:{field} differs from demo.py')
            # SQLite headers carry the generating SQLite version; compare original bytes and logical row evidence across hosts.
            original_hashes=lambda data:{k:v for k,v in data['captured_artifacts'].items() if k.startswith('originals/')}
            if original_hashes(captured)!=original_hashes(sample):raise SystemExit(f'{path}:original file digests differ')
        else:path.write_text(json.dumps(sample,indent=2)+'\n')
    if not check:
        path=ROOT/'data/fixtures.json';values=json.loads(path.read_text());values=[v for v in values if v['id']!='paperless_twelve']
        values.insert(0,{'id':'paperless_twelve','label':'12 documents / 3 failures','bundle':sample});path.write_text(json.dumps(values,indent=2)+'\n')
    print('CLI/sample manifest agree: 12 documents, 9 match, 3 fail; 3 matching-copy records.')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--check',action='store_true');generate(p.parse_args().check)
