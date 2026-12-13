"""Run pinned Paperless exporters against temporary SQLite and PostgreSQL databases."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import secrets
import shlex
import shutil
import socket
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
PINS = {'2.20.15': '05e48b23166df7c7afe6f329b460b0511a89496c',
        '3.6.0': 'a678ab4ad0b1806044dbde9bab0c51f6ac9f8ad0'}


def hashes(directory):
    return {p.relative_to(directory).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in directory.rglob('*') if p.is_file()}


def run(args):
    args.restoreset = args.restoreset.absolute()
    sources = {'2.20.15': args.source_v2.resolve(), '3.6.0': args.source_v3.resolve()}
    for version, source in sources.items():
        if subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=source, text=True).strip() != PINS[version]:
            raise ValueError(f'wrong upstream commit for {version}')
        if subprocess.check_output(['git', 'diff', '--stat'], cwd=source, text=True):
            raise ValueError(f'upstream {version} has tracked changes')
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    records = []
    result = {'format': 'restoreset-backend-exports-v1', 'upstream_commits': PINS,
              'input_kind': 'four synthetic text documents seeded through Django models; no ingestion or production data',
              'records': records, 'exports': [], 'cases': []}

    def capture(label, argv, cwd=ROOT, env=None, expected=0):
        process = subprocess.run([str(a) for a in argv], cwd=cwd, env=env, capture_output=True, text=True, timeout=300)
        (output / f'{label}.stdout.txt').write_text(process.stdout)
        (output / f'{label}.stderr.txt').write_text(process.stderr)
        records.append({'label': label, 'argv': [str(a) for a in argv], 'exit_code': process.returncode,
                        'expected_exit': expected, 'stdout': f'{label}.stdout.txt', 'stderr': f'{label}.stderr.txt'})
        if process.returncode != expected:
            raise RuntimeError(f'{label}: exit {process.returncode}; see {output / (label + ".stderr.txt")}')
        return process.stdout

    spec = importlib.util.spec_from_file_location('application_gate', ROOT / 'experiments/paperless_gate/run_gate.py')
    gate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gate)
    bins = args.postgres_bin.resolve()
    result['postgres_binary_version'] = capture('postgres-version', [bins / 'postgres', '--version']).strip()
    with tempfile.TemporaryDirectory(prefix='rs-pg-') as temporary:
        state = Path(temporary)
        cluster = state / 'cluster'
        password = secrets.token_urlsafe(32)
        password_file = state / 'password'
        password_file.write_text(password + '\n')
        password_file.chmod(0o600)
        with socket.socket() as reservation:
            reservation.bind(('127.0.0.1', 0))
            port = str(reservation.getsockname()[1])
        db_env = {**os.environ, 'PGHOST': '127.0.0.1', 'PGPORT': port, 'PGUSER': 'rs_gate', 'PGPASSWORD': password}
        capture('initdb', [bins / 'initdb', '-D', cluster, '-U', 'rs_gate', '--auth-local=trust',
                           '--auth-host=scram-sha-256', '--pwfile', password_file, '--encoding=UTF8', '--locale=C'])
        password_file.unlink()
        options = shlex.join(['-F', '-k', '', '-h', '127.0.0.1', '-p', port])
        try:
            capture('postgres-start', [bins / 'pg_ctl', '-D', cluster, '-l', state / 'postgres.log', '-o', options, '-w', 'start'])
            for version, source in sources.items():
                for backend in ('sqlite', 'postgresql'):
                    label = version + '-' + backend
                    app_state = state / label
                    env = gate.environment(source, app_state)
                    env['PAPERLESS_SECRET_KEY'] = secrets.token_urlsafe(64)
                    if backend == 'postgresql':
                        database = 'rs_' + version.replace('.', '')
                        capture(label + '-createdb', [bins / 'createdb', database], env=db_env)
                        env.update(PAPERLESS_DBENGINE='postgresql', PAPERLESS_DBHOST='127.0.0.1', PAPERLESS_DBPORT=port,
                                   PAPERLESS_DBNAME=database, PAPERLESS_DBUSER='rs_gate', PAPERLESS_DBPASS=password)
                    seed = output / (label + '-seed.json')
                    app_python = source / '.venv/bin/python'
                    capture(label + '-seed', [app_python, ROOT / 'experiments/export_compatibility/backend_worker.py',
                                              '--output', seed], source, env)
                    seed_data = json.loads(seed.read_text())
                    if seed_data['backend'] != backend or seed_data['paperless_version'] != version:
                        raise RuntimeError('actual backend/version did not match the requested matrix cell')
                    for layout, flags in (('flat', []), ('prefixed', ['--use-folder-prefix'])):
                        key = label + '-' + layout
                        export = output / key
                        export.mkdir()
                        capture(key + '-export', [app_python, source / 'src/manage.py', 'document_exporter',
                                                  export, '--no-progress-bar', *flags], source, env)
                        rows = json.loads((export / 'manifest.json').read_text())
                        documents = [row for row in rows if row['model'] == 'documents.document']
                        if len(documents) != 4:
                            raise RuntimeError('export did not retain all four seeded documents')
                        result['exports'].append({'directory': key, 'version': version, 'backend': backend,
                                                  'layout': layout, 'sha256': hashes(export), 'documents': len(documents),
                                                  'checksum_algorithm': seed_data['checksum_algorithm']})
                        backup = state / (key + '-backup')
                        (backup / 'originals').mkdir(parents=True)
                        (backup / 'backup.json').write_text('{"captured_at":"2026-12-13T00:00:00Z"}\n')
                        for row in documents:
                            shutil.copy2(export / row['__exported_file_name__'], backup / 'originals' / f'{row["pk"]}.txt')
                        for mutation in ('matching', 'missing', 'flipped', 'truncated'):
                            case = key + '-' + mutation
                            supplied, evidence = state / (case + '-input'), state / (case + '-evidence')
                            shutil.copytree(export, supplied)
                            row = documents[0]
                            target = supplied / row['__exported_file_name__']
                            content = target.read_bytes()
                            if mutation == 'missing':
                                target.unlink()
                            elif mutation == 'flipped':
                                target.write_bytes(bytes([content[0] ^ 1]) + content[1:])
                            elif mutation == 'truncated':
                                target.write_bytes(content[:len(content) // 2])
                            before = hashes(supplied)
                            expected = 0 if mutation == 'matching' else 1
                            capture(case + '-scan', [args.restoreset, 'scan-export', '--export', supplied,
                                                     '--output', evidence], expected=expected)
                            report = json.loads(capture(case + '-inspect', [args.restoreset, 'inspect', evidence / 'evidence.rl',
                                                                           '--format', 'json'], expected=expected))
                            checks = [check for check in report['checks'] if check['expected']]
                            failed = [check['id'] for check in checks if check['status'] != 'compatible']
                            wanted = [] if mutation == 'matching' else [f'document:{row["pk"]}']
                            if len(checks) != 4 or failed != wanted or any(check['witness'] != ['paperless', 'database', check['id']] for check in checks):
                                raise RuntimeError('inspection classification or witness mismatch')
                            plan = json.loads(capture(case + '-locate', [args.restoreset, 'locate', '--evidence', evidence,
                                                                         '--backups', backup, '--format', 'json']))
                            if len(plan['plan']) != len(wanted) or plan['repair_authorized']:
                                raise RuntimeError('candidate count or repair permission mismatch')
                            for item in plan['plan']:
                                selected = item['selected']
                                content = (Path(selected['backup']) / selected['path']).read_bytes()
                                if selected['sha256'] != hashlib.sha256(content).hexdigest():
                                    raise RuntimeError('candidate SHA-256 mismatch')
                            if before != hashes(supplied):
                                raise RuntimeError('frozen export was mutated')
                            result['cases'].append({'export': key, 'mutation': mutation, 'exit_code': expected,
                                                    'document_checks': 4, 'failing_document_ids': failed,
                                                    'witnesses_checked': 4, 'matching_copy_records': len(plan['plan']),
                                                    'inputs_unchanged': True})
                        print(f'{key}: 4 documents; 4 mutation cases; scan/inspect/locate passed', flush=True)
        finally:
            if (cluster / 'postmaster.pid').exists():
                capture('postgres-stop', [bins / 'pg_ctl', '-D', cluster, '-m', 'fast', '-w', 'stop'])
            if (state / 'postgres.log').exists():
                shutil.copy2(state / 'postgres.log', output / 'postgres.log')
    result['upstream_tracked_diffs'] = {v: subprocess.check_output(['git', 'diff', '--stat'], cwd=s, text=True)
                                        for v, s in sources.items()}
    if any(result['upstream_tracked_diffs'].values()):
        raise RuntimeError('upstream source changed')
    (output / 'results.json').write_text(json.dumps(result, indent=2) + '\n')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ('source-v2', 'source-v3', 'postgres-bin', 'restoreset', 'output'):
        parser.add_argument('--' + flag, type=Path, required=True)
    run(parser.parse_args())
