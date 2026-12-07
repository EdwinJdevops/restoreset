#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
: "${RESTORESET_PYTHON:=python3}"
npm ci
npm run build
npm test
"$RESTORESET_PYTHON" -m unittest discover -s native -v
