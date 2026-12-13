"""Cross-check recorded byte-scale stdout digests, witnesses and copy selections."""
import gzip
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def check(directory):
    result = json.loads((directory / 'results.json').read_text())
    for measurement in result['measurements']:
        count = measurement['documents']
        assert measurement['input_bytes_unchanged']
        streams = {}
        for stage in measurement['stages']:
            assert stage['exit_code'] == stage['expected_exit']
            raw = gzip.decompress((directory / stage['stdout']).read_bytes())
            assert hashlib.sha256(raw).hexdigest() == stage['stdout_sha256']
            assert (directory / stage['stderr_file']).read_text() == stage['stderr'] == ''
            streams[stage['stdout'].split('-', 1)[1].split('.')[0]] = raw
        inspection = json.loads(streams['inspect'])
        checks = [row for row in inspection['checks'] if row['expected']]
        assert len(checks) == count
        assert sum(row['status'] != 'compatible' for row in checks) == 3
        assert all(row['witness'] == ['paperless', 'database', row['id']] for row in checks)
        plan = json.loads(streams['locate'])
        assert len(plan['plan']) == 3 and plan['repair_authorized'] is False
        for row in plan['plan']:
            required = next(check['expected'] for check in checks if check['id'] == row['document'])
            assert row['selected']['md5'] == required
    print(f'Byte-scale capture: {count} document witnesses, 3 copy records and compressed stdout digests agree.')


if __name__ == '__main__':
    for name in ('2026-12-13-byte-scale', '2026-12-13-count-bytes'):
        check(HERE / 'runs' / name)
