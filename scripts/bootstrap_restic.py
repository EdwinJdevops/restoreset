"""Install the pinned official Linux amd64 restic comparison binary locally."""
import bz2
import hashlib
from pathlib import Path
import platform
import urllib.request

URL='https://github.com/restic/restic/releases/download/v0.18.1/restic_0.18.1_linux_amd64.bz2'
DIGEST='680838f19d67151adba227e1570cdd8af12c19cf1735783ed1ba928bc41f363d'
if platform.system()!='Linux' or platform.machine() not in ('x86_64','amd64'):
    raise SystemExit('This pinned comparison asset is Linux amd64 only.')
path=Path('.tools/restic')
if path.exists():
    raise SystemExit('Refusing to replace .tools/restic')
data=urllib.request.urlopen(URL,timeout=60).read()
if hashlib.sha256(data).hexdigest()!=DIGEST:
    raise SystemExit('Official release asset digest mismatch')
path.parent.mkdir(exist_ok=True)
with path.open('xb') as output:
    output.write(bz2.decompress(data))
path.chmod(0o755)
print('Verified restic 0.18.1 release asset SHA-256 and created .tools/restic.')
