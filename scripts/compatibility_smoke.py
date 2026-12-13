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
    sources=[('original-'+variant,ROOT/'experiments/export_compatibility/capture'/variant,2) for variant in ('flat','prefixed')]
    sources.extend((row['directory'],ROOT/'experiments/export_compatibility/backends-2026-12-13'/row['directory'],4)
                   for row in json.loads((ROOT/'experiments/export_compatibility/backends-2026-12-13/results.json').read_text())['exports'])
    for variant,source,count in sources:
        evidence=directory/variant
        result=subprocess.run([str(command),'scan-export','--export',str(source),'--output',str(evidence)],cwd=directory,capture_output=True,text=True,timeout=30)
        if result.returncode:raise RuntimeError(result.stderr)
        result=subprocess.run([str(command),'inspect',str(evidence/'evidence.rl'),'--format','json'],cwd=directory,capture_output=True,text=True,timeout=30)
        report=json.loads(result.stdout)
        if result.returncode or report['status']!='compatible' or len([r for r in report['checks'] if r['expected']])!=count:
            raise RuntimeError('Installed export roundtrip failed')
print('Installed export CLI: 10 captured exports reopened outside the checkout; matching document counts agree.')
