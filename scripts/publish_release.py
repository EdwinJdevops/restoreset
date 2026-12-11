"""Publish the tested v0.1.1 wheel; recognize or replace this run's initial release."""
import hashlib
import json
import os
from pathlib import Path
import subprocess

INITIAL_COMMIT='fae9f58a52661dbed032f3d4c046fc22463d16cd'
INITIAL_DIGEST='sha256:4682259005aca29a7d728ab59e672ea07c15ce708acab15591035aff537f1319'
TAG='v0.1.1'


def replacement_allowed(release,tag_sha):
    assets=release.get('assets',[])
    return (release.get('tag_name')==TAG and release.get('target_commitish')==INITIAL_COMMIT
            and tag_sha==INITIAL_COMMIT and not release.get('immutable') and len(assets)==1
            and assets[0].get('name')=='restoreset_evidence-0.1.1-py3-none-any.whl'
            and assets[0].get('digest')==INITIAL_DIGEST and assets[0].get('download_count')==0)


def gh(*args):
    return subprocess.run(['gh',*args],capture_output=True,text=True,check=True).stdout


def publish():
    repository=os.environ['GITHUB_REPOSITORY'];commit=os.environ['GITHUB_SHA']
    wheels=list(Path('release-wheel').glob('restoreset_evidence-0.1.1-py3-none-any.whl'))
    if len(wheels)!=1:raise RuntimeError('expected exactly one v0.1.1 wheel')
    wheel=wheels[0];digest='sha256:'+hashlib.sha256(wheel.read_bytes()).hexdigest()
    release=json.loads(gh('api',f'repos/{repository}/releases/tags/{TAG}'))
    tag=json.loads(gh('api',f'repos/{repository}/git/ref/tags/{TAG}'))['object']['sha']
    if tag==commit and any(a.get('name')==wheel.name and a.get('digest')==digest for a in release['assets']):
        print(release['html_url']);return
    if not replacement_allowed(release,tag):
        raise RuntimeError('existing release differs from the recognized zero-download initial v0.1.1; preserved unchanged')
    gh('release','delete',TAG,'--cleanup-tag','--yes')
    gh('release','create',TAG,str(wheel),'--target',commit,'--title','RestoreSet v0.1.1','--notes',
       '12-document Paperless demo: 9 matching originals, one missing, one bit-flipped and one truncated. README.md contains recorded comparison outputs, installation commands and the 390px/1280px workbench screenshots.')
    result=json.loads(gh('api',f'repos/{repository}/releases/tags/{TAG}'))
    new_tag=json.loads(gh('api',f'repos/{repository}/git/ref/tags/{TAG}'))['object']['sha']
    if new_tag!=commit or not any(a.get('name')==wheel.name and a.get('digest')==digest for a in result['assets']):
        raise RuntimeError('published tag/wheel verification differs from tested inputs')
    print(json.dumps({'release':result['html_url'],'commit':commit,'wheel_sha256':digest}))

if __name__=='__main__':publish()
