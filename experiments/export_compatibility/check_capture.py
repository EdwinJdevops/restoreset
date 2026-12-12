"""Verify the pinned exporter capture's file hashes and command outcomes."""
import hashlib
import json
from pathlib import Path


def check(directory):
    result=json.loads((directory/'results.json').read_text())
    if result['upstream_commit']!='05e48b23166df7c7afe6f329b460b0511a89496c' or result['upstream_tracked_diff']:
        raise ValueError('export capture does not identify unmodified pinned Paperless')
    if len(result['cases'])!=6 or len(result['records'])!=8:
        raise ValueError('expected two exporter runs and six adapter cases')
    for case in result['cases']:
        expected=0 if case['mutation']=='matching' else 1
        if case['exit_code']!=expected or not case['inputs_unchanged'] or case['document_checks']!=2:
            raise ValueError('export case result mismatch')
        root=directory/case['variant']
        actual={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob('*') if p.is_file()}
        if actual!=case['export_sha256']:
            raise ValueError('exported files differ from captured hashes')
    for record in result['records']:
        if not (directory/record['stdout']).is_file() or not (directory/record['stderr']).is_file():
            raise ValueError('missing raw command output')
    print('Export capture: two unmodified-exporter layouts, six adapter cases, stored file hashes agree.')


if __name__=='__main__':
    check(Path(__file__).with_name('capture'))
