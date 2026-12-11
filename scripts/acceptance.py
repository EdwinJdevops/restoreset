"""Capture fresh-clone installation and signed-evidence command outputs."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def run(output, expected_commit):
    output.mkdir(parents=True,exist_ok=False)
    records=[]
    with tempfile.TemporaryDirectory(prefix='restoreset-install-') as directory:
        root=Path(directory)
        def command(name,args,expected=0,cwd=None):
            result=subprocess.run([str(x) for x in args],cwd=cwd or root,capture_output=True,text=True,timeout=180)
            (output/f'{name}.stdout.txt').write_text(result.stdout);(output/f'{name}.stderr.txt').write_text(result.stderr)
            records.append({'name':name,'argv':[str(x) for x in args],'exit_code':result.returncode,'expected_exit':expected,'cwd':str(cwd or root)})
            if result.returncode!=expected:raise RuntimeError(f'{name}: exit {result.returncode}: {result.stderr}')
            return result
        source=root/'source'
        command('clone',['git','clone','--no-checkout','https://github.com/EdwinJdevops/restoreset.git',source])
        command('checkout',['git','checkout','--detach',expected_commit],cwd=source)
        actual=command('commit',['git','rev-parse','HEAD'],cwd=source).stdout.strip()
        if actual!=expected_commit:raise RuntimeError('fresh checkout commit differs')
        command('venv',[sys.executable,'-m','venv',root/'env'])
        python=root/'env/bin/python';cli=root/'env/bin/restoreset'
        command('pip-install',[python,'-m','pip','install',source])
        command('help',[cli,'--help'])
        evidence=root/'evidence'
        command('demo',[cli,'demo','--output',evidence])
        inspection=command('inspect',[cli,'inspect',evidence/'evidence.rl'],1)
        for text in ['12 documents | 9 match | 3 fail','missing, byte-flipped, truncated']:
            if text not in inspection.stdout:raise RuntimeError('twelve-document result differs')
        command('scan',[cli,'scan-paperless','--database',evidence/'database.sqlite3','--originals',evidence/'originals','--output',root/'scanned'],1)
        command('locate',[cli,'locate','--evidence',evidence,'--backups',evidence/'backups/2026-12-11'])
        key=root/'key';allowed=root/'allowed_signers'
        command('keygen',['ssh-keygen','-q','-t','ed25519','-N','','-f',key])
        allowed.write_text('operator '+Path(str(key)+'.pub').read_text())
        first,second=root/'cert-1.json',root/'cert-2.json'
        base=[cli,'certify','--evidence',evidence,'--key',key,'--identity','operator','--allowed-signers',allowed]
        command('certify-1',base+['--output',first])
        command('certify-2',base+['--output',second,'--previous',first])
        command('verify-cert',[cli,'verify-cert',second,'--evidence',evidence,'--allowed-signers',allowed])
        head=hashlib.sha256(second.read_bytes()).hexdigest()
        ledger=[cli,'verify-ledger',first,second,'--allowed-signers',allowed,'--expected-head',head]
        command('verify-ledger',ledger)
        value=json.loads(first.read_text());value['payload']['result']['status']='compatible';first.write_text(json.dumps(value))
        command('tamper-rejected',ledger,2)
    (output/'commands.json').write_text(json.dumps({'commit':expected_commit,'commands':records,'private_keys_retained':False},indent=2)+'\n')
    print(f'{len(records)} fresh-clone commands matched expected exits; inspect=1; tamper=2; signing key discarded.')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);p.add_argument('--expected-commit',required=True);args=p.parse_args();run(args.output.resolve(),args.expected_commit)
