"""Execute the pinned Paperless exporter and test original-file inspection."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import zipfile

ROOT=Path(__file__).resolve().parents[2]
PIN='05e48b23166df7c7afe6f329b460b0511a89496c'


def hashes(root):
    return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob('*') if p.is_file()}


def capture(argv,cwd,env,output,label):
    process=subprocess.run([str(a) for a in argv],cwd=cwd,env=env,capture_output=True,text=True,timeout=180)
    (output/f'{label}.stdout.txt').write_text(process.stdout);(output/f'{label}.stderr.txt').write_text(process.stderr)
    return {'argv':[str(a) for a in argv],'exit_code':process.returncode,'stdout':f'{label}.stdout.txt','stderr':f'{label}.stderr.txt'}


def run(upstream,app_python,restoreset,output):
    if subprocess.check_output(['git','rev-parse','HEAD'],cwd=upstream,text=True).strip()!=PIN:raise ValueError('Paperless must be pinned v2.20.15')
    if subprocess.check_output(['git','diff','--stat'],cwd=upstream,text=True):raise ValueError('Paperless source is modified')
    output.mkdir(parents=True,exist_ok=False)
    spec=importlib.util.spec_from_file_location('application_gate',ROOT/'experiments/paperless_gate/run_gate.py');gate=importlib.util.module_from_spec(spec);spec.loader.exec_module(gate)
    archive=ROOT/'experiments/paperless_gate/runs/2026-12-07/raw-evidence.zip'
    result={'upstream_commit':PIN,'fixture_archive_sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),
            'backend':'SQLite synthetic application snapshot; PostgreSQL runtime not executed','records':[],'cases':[]}
    with tempfile.TemporaryDirectory(prefix='restoreset-export-') as temp:
        state=Path(temp)
        with zipfile.ZipFile(archive) as bundle:
            for item in bundle.infolist():
                p=Path(item.filename)
                if not item.filename.startswith('snapshots/'):continue
                if p.is_absolute() or '..' in p.parts:raise ValueError('unsafe fixture path')
                bundle.extract(item,state)
        (state/'data').mkdir();shutil.copy2(state/'snapshots/db-new.sqlite3',state/'data/db.sqlite3');shutil.copytree(state/'snapshots/media-new',state/'media')
        env=gate.environment(upstream,state)
        for variant,flags in [('flat',[]),('prefixed',['--use-folder-prefix'])]:
            export=output/variant;export.mkdir()
            record=capture([app_python,upstream/'src/manage.py','document_exporter',export,'--no-progress-bar',*flags],upstream,env,output,variant)
            result['records'].append(record)
            if record['exit_code']:raise RuntimeError(f'Paperless exporter failed: {output/record["stderr"]}')
            exported_hashes=hashes(export);rows=json.loads((export/'manifest.json').read_text());documents=[r for r in rows if r['model']=='documents.document']
            for mutation in ('matching','missing','changed'):
                supplied=state/f'{variant}-{mutation}';shutil.copytree(export,supplied);first=supplied/documents[0]['__exported_file_name__']
                if mutation=='missing':first.unlink()
                elif mutation=='changed':first.write_bytes(b'intentionally changed original\n')
                before=hashes(supplied);evidence=state/f'{variant}-{mutation}-evidence';label=f'{variant}-{mutation}'
                record=capture([restoreset,'scan-export','--export',supplied,'--output',evidence],ROOT,None,output,label);result['records'].append(record)
                expected=0 if mutation=='matching' else 1
                if record['exit_code']!=expected:raise RuntimeError(f'Wrong adapter exit for {label}')
                report=json.loads((evidence/'findings.json').read_text());checks=[r for r in report['checks'] if r['expected']];failures=[r['id'] for r in checks if r['status']!='compatible']
                if len(checks)!=len(documents) or failures!=([] if mutation=='matching' else [f'document:{documents[0]["pk"]}']) or before!=hashes(supplied):raise RuntimeError(f'Adapter mismatch or mutation for {label}')
                result['cases'].append({'variant':variant,'mutation':mutation,'document_checks':len(checks),'failing_document_ids':failures,'exit_code':record['exit_code'],'inputs_unchanged':True,'export_sha256':exported_hashes})
            print(f'{variant}: {len(documents)} documents; matching/missing/changed cases passed',flush=True)
        result['upstream_tracked_diff']=subprocess.check_output(['git','diff','--stat'],cwd=upstream,text=True)
        if result['upstream_tracked_diff']:raise RuntimeError('Upstream was modified')
    (output/'results.json').write_text(json.dumps(result,indent=2)+'\n')
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for flag in ('upstream','app-python','restoreset','output'):p.add_argument('--'+flag,type=Path,required=True)
    args=p.parse_args();run(args.upstream.resolve(),args.app_python.absolute(),args.restoreset.absolute(),args.output.resolve())
