# Native Relate commands

`python/restoreset_cli/` implements the installed `restoreset` command; `native/` retains import-compatible entry points used by `python -m unittest discover -s native -v`.

```sh
.venv/bin/python -m unittest discover -s native -v
.venv/bin/python scripts/cli_smoke.py
```
