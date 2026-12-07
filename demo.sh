#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
command -v python3 >/dev/null
command -v npm >/dev/null
python3 -m venv .venv
.venv/bin/python -m pip install -r native/requirements.txt
RESTORESET_PYTHON="$PWD/.venv/bin/python" bash scripts/check.sh
printf 'Open http://127.0.0.1:8000/ (Ctrl-C stops the local server).\n'
exec .venv/bin/python -m http.server 8000 --directory dist --bind 127.0.0.1
