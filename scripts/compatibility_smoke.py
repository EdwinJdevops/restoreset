"""Exercise installed export commands outside the repository working directory."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
command=Path(sys.executable).parent/'restoreset'
with tempfile.TemporaryDirectory(prefix='restoreset-installed-export-') as temp:
    directory=Path(temp)
    for variant in ('flat','prefixed'):
        evidence=directory/variant
        result=subprocess.run([str(command),'scan-export','--export',str(ROOT/'experiments/export_compatibility/capture'/variant),'--output',str(evidence)],cwd=directory,capture_output=True,text=True,timeout=30)
        if result.returncode:raise RuntimeError(result.stderr)
        result=subprocess.run([str(command),'inspect',str(evidence/'evidence.rl'),'--format','json'],cwd=directory,capture_output=True,text=True,timeout=30)
        report=json.loads(result.stdout)
        if result.returncode or report['status']!='compatible' or len([r for r in report['checks'] if r['expected']])!=2:
            raise RuntimeError('Installed export roundtrip failed')
print('Installed export CLI: flat and prefixed captures reopened outside the checkout; two matching documents each.')
