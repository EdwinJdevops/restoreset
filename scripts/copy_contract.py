"""Check release text and the single README coverage section."""
from pathlib import Path
import re
root=Path(__file__).resolve().parents[1]
words=['place'+'holder','TO'+'DO','author '+'fills','Claims '+'to exclude','Before '+'submitting','ChatGPT '+'said','the '+'user']
paths=[root/'README.md',*list((root/'docs').rglob('*.md')),*list((root/'src').glob('*')),*list((root/'python/restoreset_cli').glob('*.py'))]
violations=[]
for path in paths:
    if path.suffix not in ('.md','.html','.mjs','.css','.py'):continue
    text=path.read_text()
    for word in words:
        if word.lower() in text.lower():violations.append(str(path.relative_to(root)))
assert not violations,violations
readme=(root/'README.md').read_text()
assert len(re.findall(r'^## Scope$',readme,re.M))==1
assert readme.count('**Covered:**')==1 and readme.count('**Not covered:**')==1
print('Release text: zero prohibited-word matches; one README coverage section.')
