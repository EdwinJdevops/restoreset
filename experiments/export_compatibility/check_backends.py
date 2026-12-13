"""Check the stored eight-export, 32-case PostgreSQL/SQLite experiment."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def check(directory):
    result = json.loads((directory / 'results.json').read_text())
    assert len(result['exports']) == 8
    assert len(result['cases']) == 32
    assert len({(e['version'], e['backend'], e['layout']) for e in result['exports']}) == 8
    assert not any(result['upstream_tracked_diffs'].values())
    for export in result['exports']:
        root = directory / export['directory']
        assert json.loads((root / 'metadata.json').read_text()) == {'version': export['version']}
        for name, digest in export['sha256'].items():
            assert hashlib.sha256((root / name).read_bytes()).hexdigest() == digest
        seed = json.loads((directory / (export['version'] + '-' + export['backend'] + '-seed.json')).read_text())
        assert seed['backend'] == export['backend']
        assert seed['paperless_version'] == export['version']
        assert len(seed['documents']) == export['documents'] == 4
    for record in result['records']:
        assert record['exit_code'] == record['expected_exit']
        assert (directory / record['stdout']).is_file()
        assert (directory / record['stderr']).is_file()
    for case in result['cases']:
        assert case['document_checks'] == case['witnesses_checked'] == 4
        assert case['inputs_unchanged']
        prefix = directory / (case['export'] + '-' + case['mutation'])
        report = json.loads(Path(str(prefix) + '-inspect.stdout.txt').read_text())
        checks = [row for row in report['checks'] if row['expected']]
        assert len(checks) == 4
        assert [r['id'] for r in checks if r['status'] != 'compatible'] == case['failing_document_ids']
        assert all(r['witness'] == ['paperless', 'database', r['id']] for r in checks)
        plan = json.loads(Path(str(prefix) + '-locate.stdout.txt').read_text())
        assert len(plan['plan']) == case['matching_copy_records'] == (0 if case['mutation'] == 'matching' else 1)
        assert plan['repair_authorized'] is False
        for row in plan['plan']:
            expected = next(check['expected'] for check in checks if check['id'] == row['document'])
            algorithm = 'md5' if len(expected) == 32 else 'sha256'
            assert row['selected'][algorithm] == expected
    print('Backend captures: 8 unmodified exports, 32 cases, witness paths and matching-copy digests agree.')


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--directory', type=Path, default=HERE / 'backends-2026-12-13')
    check(parser.parse_args().directory)
