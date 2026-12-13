"""Measure native scan/inspect/locate on generated files; no human timing claims."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import platform
import resource
import sqlite3
import subprocess
import sys
import tempfile
import time


def prepare(directory, count, bytes_per_document=None):
    originals, backup = directory/'originals', directory/'backup'
    originals.mkdir(parents=True);(backup/'originals').mkdir(parents=True)
    (backup/'backup.json').write_text(json.dumps({'captured_at':'2026-12-12T00:00:00Z'})+'\n')
    database=directory/'database.sqlite3'
    with sqlite3.connect(database) as db:
        db.execute('CREATE TABLE documents_document (id INTEGER PRIMARY KEY, filename TEXT, checksum TEXT, storage_type TEXT, deleted_at TEXT)')
        for number in range(1,count+1):
            name=f'document-{number:04}.txt';data=f'Synthetic scale input: document {number:04}.\n'.encode()
            if bytes_per_document is not None:
                if bytes_per_document < len(data) or bytes_per_document > 64*1024*1024:
                    raise ValueError('supply a document size from 64 bytes to 64 MiB')
                data=(data*((bytes_per_document+len(data)-1)//len(data)))[:bytes_per_document]
            db.execute("INSERT INTO documents_document VALUES (?, ?, ?, 'unencrypted', NULL)",(number,name,hashlib.md5(data).hexdigest()))
            (backup/'originals'/name).write_bytes(data)
            if number==count-2:continue
            actual=data if number<count-2 else b'different bytes' if number==count-1 else data[:len(data)//2]
            (originals/name).write_bytes(actual)
    return database,originals,backup


def hashes(directory):
    return {str(p.relative_to(directory)):hashlib.sha256(p.read_bytes()).hexdigest() for p in directory.rglob('*') if p.is_file()}


def worker(argv,measurement):
    from restoreset_cli.cli import main
    started=time.perf_counter();code=main(argv);usage=resource.getrusage(resource.RUSAGE_SELF)
    Path(measurement).write_text(json.dumps({'elapsed_seconds':time.perf_counter()-started,'process_peak_rss_kib_linux':usage.ru_maxrss})+'\n')
    return code


def run(output,sizes,bytes_per_document=None):
    output.mkdir(parents=True,exist_ok=False)
    result={'format':'restoreset-native-scale-v1','python':platform.python_version(),'platform':platform.platform(),'measurements':[],
            'bytes_per_document':bytes_per_document,
            'limits':'One synthetic run per size on this machine. Elapsed time wraps CLI main in a fresh process; peak RSS includes Python imports. Not disk-throughput, production, human or cross-tool performance evidence.'}
    with tempfile.TemporaryDirectory(prefix='restoreset-scale-') as temp:
        for count in sizes:
            state=Path(temp)/str(count);database,originals,backup=prepare(state,count,bytes_per_document);before=hashes(state)
            evidence=state/'evidence';profile='standard' if count<=124 else 'large';stages=[]
            commands=[('scan',['scan-paperless','--database',str(database),'--originals',str(originals),'--output',str(evidence),'--profile',profile],1),
                      ('inspect',['inspect',str(evidence/'evidence.rl'),'--format','json'],1),
                      ('locate',['locate','--evidence',str(evidence),'--backups',str(backup),'--format','json'],0)]
            for stage,argv,expected in commands:
                measurement=state/f'{stage}-measurement.json'
                process=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--worker',str(measurement),'--',*argv],capture_output=True,text=True,timeout=120)
                if process.returncode!=expected:raise RuntimeError(f'{count}/{stage}: {process.returncode}: {process.stderr}')
                (output/f'{count}-{stage}.stdout.txt.gz').write_bytes(gzip.compress(process.stdout.encode(),mtime=0))
                (output/f'{count}-{stage}.stderr.txt').write_text(process.stderr)
                record={'argv':argv,'exit_code':process.returncode,'expected_exit':expected,**json.loads(measurement.read_text()),
                        'stdout_sha256':hashlib.sha256(process.stdout.encode()).hexdigest(),'stderr':process.stderr,
                        'stdout':f'{count}-{stage}.stdout.txt.gz','stderr_file':f'{count}-{stage}.stderr.txt'}
                if stage=='inspect':
                    report=json.loads(process.stdout);checks=[r for r in report['checks'] if r['expected']]
                    failures=[r['id'] for r in checks if r['status']!='compatible']
                    if len(checks)!=count or set(failures)!={f'document:{n}' for n in range(count-2,count+1)}:raise RuntimeError('Document classification mismatch')
                    if any(r['witness']!=['paperless','database',r['id']] for r in checks):raise RuntimeError('Witness mismatch')
                    record.update(document_checks=len(checks),failing_document_ids=failures,witnesses_checked=len(checks))
                elif stage=='locate':
                    plan=json.loads(process.stdout)
                    if len(plan['plan'])!=3 or plan['repair_authorized']:raise RuntimeError('Candidate count or repair approval mismatch')
                    for row in plan['plan']:
                        selected=row['selected'];content=(Path(selected['backup'])/selected['path']).read_bytes()
                        if hashlib.sha256(content).hexdigest()!=selected['sha256']:raise RuntimeError('Candidate digest mismatch')
                    record['candidate_records']=len(plan['plan'])
                else:record['stdout_first_lines']=process.stdout.splitlines()[:4]
                stages.append(record)
            after={name:value for name,value in hashes(state).items() if name=='database.sqlite3' or name.startswith(('originals/','backup/'))}
            if before!=after:raise RuntimeError('Input mutation')
            result['measurements'].append({'documents':count,'profile':profile,'input_bytes':sum((state/name).stat().st_size for name in before),
                'input_hashes_sha256':hashlib.sha256(json.dumps(before,sort_keys=True).encode()).hexdigest(),'input_bytes_unchanged':True,
                'evidence_store_bytes':(evidence/'evidence.rl').stat().st_size,'stages':stages})
            (output/'results.json').write_text(json.dumps(result,indent=2)+'\n')
            print(json.dumps({'documents':count,'profile':profile,'stages':[{k:r[k] for k in ('exit_code','elapsed_seconds','process_peak_rss_kib_linux')} for r in stages],'inputs_unchanged':True}),flush=True)
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path);p.add_argument('--sizes',type=int,nargs='+',default=[124,512,1024]);p.add_argument('--worker');p.add_argument('--bytes-per-document',type=int)
    args,rest=p.parse_known_args()
    if args.worker:raise SystemExit(worker(rest[1:] if rest[:1]==['--'] else rest,args.worker))
    if not args.output or rest or any(n<4 or n>1024 for n in args.sizes):p.error('supply --output and sizes between 4 and 1024')
    if args.bytes_per_document is not None and not 64<=args.bytes_per_document<=64*1024*1024:p.error('document size must be from 64 bytes to 64 MiB')
    run(args.output,args.sizes,args.bytes_per_document)
