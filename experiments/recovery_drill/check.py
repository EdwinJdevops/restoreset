"""Cross-check captured recovery outcomes against public source digests and retained failures."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def check(directory):
    result = json.loads((directory / 'results.json').read_text())
    corpus = json.loads((HERE / 'corpus.json').read_text())
    seed = json.loads((directory / 'corpus-ingest.json').read_text())
    restored = json.loads((directory / 'corpus-import.json').read_text())
    by_title = {row['id']: row for row in corpus['documents']}
    assert len(seed['documents']) == len(restored['documents']) == len(by_title) == 6
    expected = {}
    for row in seed['documents']:
        assert row['expected_sha256'] == row['responses']['download']['sha256'] == by_title[row['title']]['sha256']
        assert row['responses']['download']['status'] == row['responses']['thumb']['status'] == 200
        assert row['content_characters'] > 0 and row['page_count'] > 0
        expected[row['id']] = by_title[row['title']]['sha256']
    for row in restored['documents']:
        assert row['responses']['download']['sha256'] == expected[row['id']]
        assert row['responses']['download']['status'] == row['responses']['thumb']['status'] == 200
    assert {r['id']: r['content_sha256'] for r in restored['documents']} == {r['id']: r['content_sha256'] for r in seed['documents']}
    network = json.loads((directory / 'http-downloads.json').read_text())
    assert len(network) == 6
    assert all(row['status'] == 200 and row['sha256'] == expected[row['document']] for row in network)
    module = json.loads((directory / 'installed-module.stdout.txt').read_text())
    assert module['django_present'] is False and 'site-packages' in module['module']
    report = json.loads((directory / 'demo-repaired-inspect.stdout.txt').read_text())
    checks = [row for row in report['checks'] if row['expected']]
    assert len(checks) == 12 and all(row['status'] == 'compatible' for row in checks)
    assert result['synthetic']['initial_matches'] == 9 and result['synthetic']['initial_failures'] == 3
    assert len(result['synthetic']['copied']) == 3 and result['synthetic']['source_inputs_unchanged']
    plan = json.loads((directory / 'corpus-locate.stdout.txt').read_text())
    assert len(plan['plan']) == 3 and plan['repair_authorized'] is False
    for row in plan['plan']:
        assert row['selected']['sha256'] == expected[int(row['document'].split(':')[1])]
        assert Path(row['selected']['backup']).name == 'backup-good'
    broken = json.loads((directory / 'corpus-broken-inspect.stdout.txt').read_text())
    failures = {row['id'] for row in broken['checks'] if row['status'] == 'contradicted'}
    assert failures == set(result['public_corpus']['injected_mutations'])
    for row in broken['checks']:
        if row['expected']:
            assert row['witness'] == ['paperless', 'database', row['id']]
    baseline = json.loads((directory / 'paperless-sanity.json').read_text())['sanity']
    assert baseline['has_error'] and baseline['document_error_count'] == 3
    assert {f'document:{n}' for n in baseline['error_document_ids']} == failures
    assert result['comparison']['detection_advantage'] is False
    assert result['comparison']['paperless_sanity_cli_exit'] == 0
    controls = result['controls']
    assert controls['partial_repair'] == {'copied': 1, 'remaining_conflicts': 2}
    assert controls['unavailable_copy']['not_found'] == 1 and controls['unavailable_copy']['staging_unchanged']
    assert controls['omitted_target'] == {'reference_scan_exit': 0, 'recovered_documents': 5, 'required_documents': 6, 'target_complete': False}
    assert controls['missing_thumbnail']['reference_scan_exit'] == 0 and controls['missing_thumbnail']['application_thumbnail_requirement_failed']
    assert result['public_corpus']['restored_originals'] == 6
    assert result['public_corpus']['pages'] == sum(row['page_count'] for row in seed['documents']) == 301
    assert result['public_corpus']['original_bytes'] == sum(row['bytes'] for row in corpus['documents'])
    assert result['public_corpus']['frozen_inputs_unchanged'] and result['upstream_tracked_diff'] == ''
    for record in result['records']:
        assert (directory / record['stdout']).is_file() and (directory / record['stderr']).is_file()
        if type(record['expected_exit']) is int:
            assert record['exit_code'] == record['expected_exit']
    assert result['corpus_manifest_sha256'] == hashlib.sha256((HERE / 'corpus.json').read_bytes()).hexdigest()
    assert result['driver_sha256'] == hashlib.sha256((HERE / 'run.py').read_bytes()).hexdigest()
    assert result['application_worker_sha256'] == hashlib.sha256((HERE / 'application.py').read_bytes()).hexdigest()
    print('Recovery replay: 12/12 synthetic; 6/6 public-PDF HTTP downloads; 301 pages; 4 negative controls; Paperless also detects all 3 original-file faults.')


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--directory', type=Path, default=HERE / 'runs/2026-12-13')
    check(parser.parse_args().directory)
