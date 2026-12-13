"""Break private backups, stage printed candidates, and test a fresh application restore."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import secrets
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.request

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PIN = 'a678ab4ad0b1806044dbde9bab0c51f6ac9f8ad0'


def hashes(directory):
    return {p.relative_to(directory).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in directory.rglob('*') if p.is_file()}


def private_path(root, relative):
    if not isinstance(relative, str) or not relative or '\\' in relative:
        raise ValueError('a relative drill path is required')
    if relative.startswith('/') or any(part in ('', '.', '..') for part in relative.split('/')):
        raise ValueError('drill path traversal is forbidden')
    target = root
    for part in relative.split('/'):
        target = target / part
        if target.is_symlink():
            raise ValueError('drill paths must not use symlinks')
    return target


def apply_candidates(plan, destinations, expected, stage, backups, limit=None):
    """Preflight the whole plan before copying into the experiment's private staging tree."""
    if stage.is_symlink() or not stage.is_dir():
        raise ValueError('private staging directory required')
    allowed = {p.resolve() for p in backups}
    if any(stage.resolve().is_relative_to(root) for root in allowed):
        raise ValueError('staging must be outside backup roots')
    prepared, seen = [], set()
    for row in plan['plan']:
        document, selected = row['document'], row.get('selected')
        if document in seen or document not in destinations or row['status'] != 'candidate' or selected is None:
            raise ValueError('no complete candidate plan; zero copies applied')
        seen.add(document)
        root = Path(selected['backup'])
        if root.is_symlink() or root.resolve() not in allowed:
            raise ValueError('candidate backup is outside this drill')
        source, target = private_path(root, selected['path']), private_path(stage, destinations[document])
        content = source.read_bytes()
        sha = hashlib.sha256(content).hexdigest()
        if sha != selected['sha256'] or sha != expected[document]:
            raise ValueError('candidate disagrees with the independent source digest')
        prepared.append((document, content, target, sha))
    if seen != set(destinations):
        raise ValueError('candidate plan does not cover all failing documents')
    copied = []
    for document, content, target, sha in prepared[:limit]:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
        copied.append({'document': document, 'path': target.relative_to(stage).as_posix(), 'sha256': sha})
    return copied


def run(args):
    upstream, wheel, corpus = args.upstream.resolve(), args.wheel.resolve(), args.corpus.resolve()
    if subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=upstream, text=True).strip() != PIN:
        raise ValueError('Paperless source must be pinned v3.6.0')
    if subprocess.check_output(['git', 'diff', '--stat'], cwd=upstream, text=True):
        raise ValueError('Paperless tracked source must be unmodified')
    source = json.loads((HERE / 'corpus.json').read_text())
    for row in source['documents']:
        content = (corpus / row['filename']).read_bytes()
        if len(content) != row['bytes'] or hashlib.sha256(content).hexdigest() != row['sha256']:
            raise ValueError('public corpus differs from its pinned download record')
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    records = []
    result = {'format': 'restoreset-recovery-drill-v1', 'upstream_commit': PIN,
              'python': platform.python_version(), 'platform': platform.platform(),
              'wheel_sha256': hashlib.sha256(wheel.read_bytes()).hexdigest(),
              'corpus_manifest_sha256': hashlib.sha256((HERE / 'corpus.json').read_bytes()).hexdigest(),
              'records': records, 'controls': {},
              'measurement': 'automated machine drill; no independent participant or operator timing measurement',
              'application_mode': 'actual synchronous consumption task, OCR off, no archive generation, SQLite, memory task/channel transport',
              'execution': 'CLI prints a read-only plan; this experiment explicitly copies candidates only into private staging'}
    env = {k: v for k, v in os.environ.items() if k not in ('PYTHONPATH', 'VIRTUAL_ENV')}

    def capture(label, argv, cwd, environment=env, expected=0):
        started = time.perf_counter()
        process = subprocess.run([str(a) for a in argv], cwd=cwd, env=environment,
                                 capture_output=True, text=True, timeout=300)
        (output / f'{label}.stdout.txt').write_text(process.stdout)
        (output / f'{label}.stderr.txt').write_text(process.stderr)
        records.append({'label': label, 'argv': [str(a) for a in argv], 'exit_code': process.returncode,
                        'expected_exit': expected, 'elapsed_seconds_machine': time.perf_counter() - started,
                        'stdout': f'{label}.stdout.txt', 'stderr': f'{label}.stderr.txt'})
        if expected is not None and process.returncode != expected:
            raise RuntimeError(f'{label}: exit {process.returncode}; see {output / (label + ".stderr.txt")}')
        return process

    with tempfile.TemporaryDirectory(prefix='restoreset-drill-') as temporary:
        state = Path(temporary)
        clean = state / 'installed'
        capture('clean-venv', [sys.executable, '-m', 'venv', clean], state)
        python, command = clean / 'bin/python', clean / 'bin/restoreset'
        capture('install-wheel', [python, '-m', 'pip', 'install', wheel], state)
        capture('installed-module', [python, '-c', 'import json,importlib.util,restoreset_cli;print(json.dumps({"module":restoreset_cli.__file__,"version":restoreset_cli.__version__,"django_present":importlib.util.find_spec("django") is not None}))'], state)
        demo = state / 'demo'
        capture('demo', [command, 'demo', '--output', demo], state)
        capture('demo-inspect', [command, 'inspect', demo / 'evidence.rl', '--format', 'json'], state, expected=1)
        backup = demo / 'backups/2026-12-11'
        before = hashes(demo)
        plan = json.loads(capture('demo-locate', [command, 'locate', '--evidence', demo, '--backups', backup, '--format', 'json'], state).stdout)
        if hashes(demo) != before:
            raise RuntimeError('demo locate mutated its inputs')
        with sqlite3.connect((demo / 'database.sqlite3').as_uri() + '?mode=ro', uri=True) as db:
            rows = db.execute('SELECT id,filename FROM documents_document ORDER BY id').fetchall()
        destinations = {f'document:{n}': name for n, name in rows if n >= 10}
        expected = {key: hashlib.sha256((backup / 'originals' / name).read_bytes()).hexdigest() for key, name in destinations.items()}
        stage = state / 'demo-staged'
        shutil.copytree(demo / 'originals', stage)
        copied = apply_candidates(plan, destinations, expected, stage, [backup])
        repaired = state / 'demo-repaired-evidence'
        capture('demo-repaired-scan', [command, 'scan-paperless', '--database', demo / 'database.sqlite3', '--originals', stage, '--output', repaired], state)
        report = json.loads(capture('demo-repaired-inspect', [command, 'inspect', repaired / 'evidence.rl', '--format', 'json'], state).stdout)
        checks = [row for row in report['checks'] if row['expected']]
        if len(checks) != 12 or any(row['status'] != 'compatible' for row in checks) or hashes(demo) != before:
            raise RuntimeError('12-document staged recovery did not pass or changed source inputs')
        result['synthetic'] = {'initial_matches': 9, 'initial_failures': 3, 'copied': copied, 'repaired_checks': len(checks), 'source_inputs_unchanged': True}
        print('Synthetic: 9/12 before; 12/12 after 3 staged copies; source inputs unchanged.', flush=True)

        spec = importlib.util.spec_from_file_location('gate_environment', ROOT / 'experiments/paperless_gate/run_gate.py')
        gate = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(gate)
        app_python, secret = upstream / '.venv/bin/python', secrets.token_urlsafe(64)

        def app_env(directory):
            settings = gate.environment(upstream, directory)
            scratch = directory / 'scratch'
            scratch.mkdir(exist_ok=True)
            settings.update(PAPERLESS_SECRET_KEY=secret, PAPERLESS_SCRATCH_DIR=str(scratch),
                            PAPERLESS_CHANNELS_BACKEND='channels.layers.InMemoryChannelLayer', PAPERLESS_OCR_MODE='off',
                            PAPERLESS_ARCHIVE_FILE_GENERATION='never', PAPERLESS_AI_ENABLED='false')
            return settings

        def application(label, action, directory, export=None, expected=0):
            argv = [app_python, HERE / 'application.py', action, '--result', output / (label + '.json')]
            if action == 'ingest':
                argv.extend(['--corpus', corpus, '--corpus-manifest', HERE / 'corpus.json'])
            if export is not None:
                argv.extend(['--export', export])
            process = capture(label, argv, upstream, app_env(directory), expected)
            return process, json.loads((output / (label + '.json')).read_text()) if process.returncode == 0 else None

        healthy = state / 'healthy-app'
        _, seed = application('corpus-ingest', 'ingest', healthy)
        by_title = {row['id']: row for row in source['documents']}
        if len(seed['documents']) != len(by_title):
            raise RuntimeError('ingestion omitted a source PDF')
        for document in seed['documents']:
            if document['responses']['download']['sha256'] != by_title[document['title']]['sha256']:
                raise RuntimeError('healthy original download differs from its public source')
        good = state / 'backup-good'
        good.mkdir()
        application('corpus-export', 'export', healthy, good)
        damaged_app = state / 'damaged-app'
        shutil.copytree(healthy, damaged_app)
        for document, mutation in zip(seed['documents'][:3], ('missing', 'flipped', 'truncated')):
            path = damaged_app / 'media/documents/originals' / document['filename']
            content = path.read_bytes()
            if mutation == 'missing':
                path.unlink()
            elif mutation == 'flipped':
                path.write_bytes(bytes([content[0] ^ 1]) + content[1:])
            else:
                path.write_bytes(content[:len(content) // 2])
        sanity_command = capture('paperless-sanity-cli', [app_python, upstream / 'src/manage.py', 'document_sanity_checker', '--no-progress-bar'], upstream, app_env(damaged_app))
        _, sanity = application('paperless-sanity', 'sanity', damaged_app)
        error_ids = sanity['sanity']['error_document_ids']
        if error_ids != [d['id'] for d in seed['documents'][:3]]:
            raise RuntimeError('Paperless baseline did not diagnose the three original-file faults')
        result['comparison'] = {'paperless_version': '3.6.0', 'paperless_error_document_ids': error_ids,
                                'paperless_sanity_cli_exit': sanity_command.returncode,
                                'restoreset_failing_document_ids': [f'document:{n}' for n in error_ids],
                                'restoreset_broken_scan_exit': 1, 'detection_advantage': False,
                                'restoreset_copy_plan_records': 3}
        manifest = json.loads((good / 'manifest.json').read_text())
        documents = [row for row in manifest if row['model'] == 'documents.document']
        docs = {f'document:{row["pk"]}': row for row in documents}
        (good / 'backup.json').write_text('{"captured_at":"2026-12-11T00:00:00Z"}\n')
        damaged, newer = state / 'damaged-export', state / 'backup-newer-corrupt'
        shutil.copytree(good, damaged)
        mutations = {}
        for row, mutation in zip(documents[:3], ('missing', 'flipped', 'truncated')):
            path = damaged / row['__exported_file_name__']
            content = path.read_bytes()
            if mutation == 'missing':
                path.unlink()
            elif mutation == 'flipped':
                path.write_bytes(bytes([content[0] ^ 1]) + content[1:])
            else:
                path.write_bytes(content[:len(content) // 2])
            mutations[f'document:{row["pk"]}'] = mutation
        shutil.copytree(damaged, newer)
        (newer / 'backup.json').write_text('{"captured_at":"2026-12-12T00:00:00Z"}\n')
        frozen = {p: hashes(p) for p in (good, newer, damaged)}
        evidence = state / 'damaged-evidence'
        capture('corpus-broken-scan', [command, 'scan-export', '--export', damaged, '--output', evidence], state, expected=1)
        broken = json.loads(capture('corpus-broken-inspect', [command, 'inspect', evidence / 'evidence.rl', '--format', 'json'], state, expected=1).stdout)
        if {row['id'] for row in broken['checks'] if row['status'] == 'contradicted'} != set(mutations):
            raise RuntimeError('broken PDF classification did not match injected faults')
        plan = json.loads(capture('corpus-locate', [command, 'locate', '--evidence', evidence, '--backups', newer, good, '--format', 'json'], state).stdout)
        if len(plan['plan']) != 3 or any(Path(row['selected']['backup']) != good for row in plan['plan']):
            raise RuntimeError('planner selected a wrong candidate or the newer corrupt backup')
        destinations = {key: docs[key]['__exported_file_name__'] for key in mutations}
        expected = {key: by_title[docs[key]['fields']['title']]['sha256'] for key in mutations}
        partial_stage = state / 'partial-staged'
        shutil.copytree(damaged, partial_stage)
        partial = apply_candidates(plan, destinations, expected, partial_stage, [good, newer], limit=1)
        partial_evidence = state / 'partial-evidence'
        capture('partial-scan', [command, 'scan-export', '--export', partial_stage, '--output', partial_evidence], state, expected=1)
        partial_report = json.loads(capture('partial-inspect', [command, 'inspect', partial_evidence / 'evidence.rl', '--format', 'json'], state, expected=1).stdout)
        remaining = sum(row['status'] == 'contradicted' for row in partial_report['checks'])
        if remaining != 2:
            raise RuntimeError('partial-repair control did not retain two failures')
        result['controls']['partial_repair'] = {'copied': len(partial), 'remaining_conflicts': remaining}
        staged = state / 'corpus-staged'
        shutil.copytree(damaged, staged)
        copied = apply_candidates(plan, destinations, expected, staged, [good, newer])
        capture('corpus-repaired-scan', [command, 'scan-export', '--export', staged, '--output', state / 'repaired-evidence'], state)
        restored = state / 'restored-app'
        _, imported = application('corpus-import', 'import', restored, staged)
        expected_ids = {d['id']: by_title[d['title']]['sha256'] for d in seed['documents']}
        actual_ids = {d['id']: d['responses']['download']['sha256'] for d in imported['documents'] if d['responses']['download']['status'] == 200}
        if actual_ids != expected_ids or any(d['responses']['thumb']['status'] != 200 for d in imported['documents']):
            raise RuntimeError('fresh import did not serve all six originals and thumbnails')
        if {d['id']: d['content_sha256'] for d in seed['documents']} != {d['id']: d['content_sha256'] for d in imported['documents']}:
            raise RuntimeError('fresh import changed extracted text')
        ready, token = state / 'server-ready.json', secrets.token_hex(20)
        argv = [str(app_python), str(HERE / 'application.py'), 'serve', '--result', str(ready)]
        with (output / 'http-server.stdout.txt').open('w') as stdout, (output / 'http-server.stderr.txt').open('w') as stderr:
            server = subprocess.Popen(argv, cwd=upstream, env=app_env(restored), stdin=subprocess.PIPE, stdout=stdout, stderr=stderr, text=True)
            try:
                server.stdin.write(token + '\n')
                server.stdin.close()
                deadline = time.monotonic() + 30
                while not ready.exists() and server.poll() is None and time.monotonic() < deadline:
                    time.sleep(0.1)
                if not ready.exists():
                    raise RuntimeError('fresh loopback HTTP server did not start')
                port = json.loads(ready.read_text())['port']
                network = []
                for document in seed['documents']:
                    request = urllib.request.Request(f'http://127.0.0.1:{port}/api/documents/{document["id"]}/download/', headers={'Authorization': 'Token ' + token})
                    with urllib.request.urlopen(request, timeout=30) as response:
                        content, status = response.read(), response.status
                    sha = hashlib.sha256(content).hexdigest()
                    if status != 200 or sha != expected_ids[document['id']]:
                        raise RuntimeError('HTTP recovery oracle disagrees with source bytes')
                    network.append({'document': document['id'], 'status': status, 'bytes': len(content), 'sha256': sha})
                (output / 'http-downloads.json').write_text(json.dumps(network, indent=2) + '\n')
                result['http_downloads'] = network
            finally:
                server.terminate()
                server.wait(timeout=30)
            records.append({'label': 'fresh-http-server', 'argv': argv, 'exit_code': server.returncode,
                            'expected_exit': 'terminated by harness after requests', 'stdout': 'http-server.stdout.txt', 'stderr': 'http-server.stderr.txt'})
        unavailable = state / 'backup-unavailable'
        shutil.copytree(good, unavailable)
        (unavailable / documents[0]['__exported_file_name__']).unlink()
        missing = json.loads(capture('missing-copy-locate', [command, 'locate', '--evidence', evidence, '--backups', newer, unavailable, '--format', 'json'], state, expected=1).stdout)
        refusal = state / 'missing-copy-stage'
        shutil.copytree(damaged, refusal)
        before = hashes(refusal)
        try:
            apply_candidates(missing, destinations, expected, refusal, [newer, unavailable])
        except ValueError as error:
            refusal_message = str(error)
        else:
            raise RuntimeError('incomplete plan was applied')
        if hashes(refusal) != before:
            raise RuntimeError('incomplete-plan refusal wrote files')
        result['controls']['unavailable_copy'] = {'not_found': sum(r['status'] == 'not_found' for r in missing['plan']), 'staging_unchanged': True, 'refusal': refusal_message}
        omitted = state / 'omitted-export'
        shutil.copytree(good, omitted)
        last = documents[-1]
        (omitted / 'manifest.json').write_text(json.dumps([row for row in manifest if row != last]))
        (omitted / last['__exported_file_name__']).unlink()
        capture('omitted-target-scan', [command, 'scan-export', '--export', omitted, '--output', state / 'omitted-evidence'], state)
        _, subset = application('omitted-target-import', 'import', state / 'omitted-app', omitted)
        recovered = [d['id'] for d in subset['documents'] if d['responses']['download']['status'] == 200 and d['responses']['download']['sha256'] == expected_ids.get(d['id'])]
        if len(recovered) != len(documents) - 1:
            raise RuntimeError('omitted-target control did not preserve exactly five of six targets')
        result['controls']['omitted_target'] = {'reference_scan_exit': 0, 'recovered_documents': len(recovered), 'required_documents': len(documents), 'target_complete': False}
        thumbnail = state / 'missing-thumbnail-export'
        shutil.copytree(good, thumbnail)
        (thumbnail / documents[0]['__exported_thumbnail_name__']).unlink()
        capture('missing-thumbnail-scan', [command, 'scan-export', '--export', thumbnail, '--output', state / 'thumbnail-evidence'], state)
        process, thumb_report = application('missing-thumbnail-import', 'import', state / 'thumbnail-app', thumbnail, expected=None)
        failed = process.returncode != 0 or any(d['responses']['thumb']['status'] != 200 for d in thumb_report['documents'])
        if not failed:
            raise RuntimeError('missing-thumbnail control did not expose its excluded requirement')
        result['controls']['missing_thumbnail'] = {'reference_scan_exit': 0, 'application_import_exit': process.returncode, 'application_thumbnail_requirement_failed': True}
        if any(hashes(path) != original for path, original in frozen.items()):
            raise RuntimeError('CLI/drill modified a frozen export or backup')
        if any(hashlib.sha256((corpus / row['filename']).read_bytes()).hexdigest() != row['sha256'] for row in source['documents']):
            raise RuntimeError('source corpus changed')
        result['public_corpus'] = {'documents': len(documents), 'pages': sum(d['page_count'] for d in seed['documents']),
                                   'original_bytes': sum(row['bytes'] for row in source['documents']), 'injected_mutations': mutations,
                                   'copied': copied, 'restored_originals': len(actual_ids), 'restored_text_digests_equal': True, 'frozen_inputs_unchanged': True}
        result['upstream_tracked_diff'] = subprocess.check_output(['git', 'diff', '--stat'], cwd=upstream, text=True)
        if result['upstream_tracked_diff']:
            raise RuntimeError('Paperless tracked source changed')
    result['driver_sha256'] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    result['application_worker_sha256'] = hashlib.sha256((HERE / 'application.py').read_bytes()).hexdigest()
    (output / 'results.json').write_text(json.dumps(result, indent=2) + '\n')
    print(f'Public corpus: {len(documents)} originals restored; {result["public_corpus"]["pages"]} pages; 4 negative controls passed.', flush=True)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ('upstream', 'wheel', 'corpus', 'output'):
        parser.add_argument('--' + flag, type=Path, required=True)
    run(parser.parse_args())
