#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
command -v node >/dev/null || export PATH="/Applications/ChatGPT.app/Contents/Resources:$PATH"
mkdir -p runs
node_modules/.bin/esbuild app.jsx --bundle --minify --outfile=runs/app.js
if [ -z "${PYTHON:-}" ]; then
  PYTHON=python3
  if [ -x "$HOME/anaconda3/bin/python" ]; then PYTHON="$HOME/anaconda3/bin/python"; fi
fi
exec "$PYTHON" -m uvicorn dashboard:app --host 127.0.0.1 --port 8040 --no-access-log
