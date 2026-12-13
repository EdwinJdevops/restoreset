"""Download only the six recorded NIST PDFs; reject changed bytes."""
import argparse
import hashlib
import json
from pathlib import Path
import urllib.request

HERE = Path(__file__).resolve().parent


def fetch(output):
    manifest = json.loads((HERE / 'corpus.json').read_text())
    output.mkdir(parents=True, exist_ok=False)
    for row in manifest['documents']:
        request = urllib.request.Request(row['url'], headers={'User-Agent': 'RestoreSet-recovery-drill/1'})
        with urllib.request.urlopen(request, timeout=60) as response:
            if not response.url.startswith('https://nvlpubs.nist.gov/'):
                raise ValueError('unexpected corpus download host')
            content = response.read(16 * 1024 * 1024 + 1)
        if len(content) != row['bytes'] or hashlib.sha256(content).hexdigest() != row['sha256']:
            raise ValueError(f'published bytes changed: {row["id"]}; review the source before updating corpus.json')
        (output / row['filename']).write_bytes(content)
        print(f'{row["id"]}: {len(content)} bytes sha256={row["sha256"]}', flush=True)
    (output / 'NOTICE.txt').write_text('\n'.join(row['citation'] for row in manifest['documents']) +
                                     '\nReuse terms: ' + manifest['permission_url'] + '\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    fetch(parser.parse_args().output)
