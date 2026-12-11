"""Generate the twelve-document SQLite/original-file example."""
import hashlib
import json
from pathlib import Path
import sqlite3

from .collector import collect
from .core import build_store, graph_report
from .report import render, html_report


def demo(output: Path) -> dict:
    if output.exists():
        raise FileExistsError('refusing to overwrite an evidence directory')
    output.mkdir(parents=True)
    originals=output/'originals'; originals.mkdir()
    database=output/'database.sqlite3'
    classes={10:'missing',11:'byte-flipped',12:'truncated'}
    backup=output/'backups/2026-12-11';(backup/'originals').mkdir(parents=True)
    (backup/'backup.json').write_text(json.dumps({'captured_at':'2026-12-11T00:00:00Z','originals':'originals'})+'\n')
    with sqlite3.connect(database) as db:
        db.execute('CREATE TABLE documents_document (id INTEGER PRIMARY KEY, filename TEXT, checksum TEXT, storage_type TEXT, deleted_at TEXT)')
        for number in range(1,13):
            name=f'document-{number:02}.txt'
            expected=(f'Paperless document {number:02}: original bytes for recovery.\n').encode()
            db.execute('INSERT INTO documents_document VALUES (?, ?, ?, ?, NULL)',(number,name,hashlib.md5(expected).hexdigest(),'unencrypted'))
            (backup/'originals'/name).write_bytes(expected)
            actual=expected
            if number==10: continue
            if number==11:
                value=bytearray(expected);value[0]^=1;actual=bytes(value)
            if number==12: actual=expected[:len(expected)//2]
            (originals/name).write_bytes(actual)
    evidence=collect(database,originals)
    for node in evidence['nodes']:
        if node['id'].startswith('document:'):
            number=int(node['id'].split(':')[1])
            node['failure_class']=classes.get(number,'')
    evidence['title']='12 Paperless documents: 9 match, 3 fail'
    evidence['example_failure_labels']='demo.py creates document:10 absent, document:11 with one flipped bit, document:12 with half the bytes; these labels are creation facts, not inference from MD5.'
    store=output/'evidence.rl'
    build_store(store,evidence['nodes'],[tuple(edge) for edge in evidence['edges']])
    report=graph_report(store,'paperless')
    evidence['native_reference']={'paperless':report}
    evidence['native_graph_sha256']=hashlib.sha256(store.read_bytes()).hexdigest()
    (output/'manifest.json').write_text(json.dumps(evidence,indent=2)+'\n')
    from .locate import locate
    plan=locate(output,[backup])
    for item in plan['plan']:
        for candidate in item.get('equally_new_candidates',[]):
            candidate['backup']=Path(candidate['backup']).relative_to(output.resolve()).as_posix()
        if item.get('selected'):
            item['selected']['backup']=Path(item['selected']['backup']).relative_to(output.resolve()).as_posix() if Path(item['selected']['backup']).is_absolute() else item['selected']['backup']
    evidence['matching_copies']=plan['plan']
    (output/'manifest.json').write_text(json.dumps(evidence,indent=2)+'\n')
    (output/'findings.json').write_text(render(report,'paperless','json'))
    (output/'report.html').write_text(html_report(report,'paperless'))
    sums={name:hashlib.sha256((output/name).read_bytes()).hexdigest() for name in ('evidence.rl','manifest.json','findings.json','report.html')}
    (output/'SHA256SUMS.json').write_text(json.dumps(sums,indent=2)+'\n')
    return report
