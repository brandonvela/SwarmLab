#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
command -v node >/dev/null || export PATH="/Applications/ChatGPT.app/Contents/Resources:$PATH"
if [ -z "${PYTHON:-}" ] && [ -x "$HOME/anaconda3/bin/python" ]; then
  PYTHON="$HOME/anaconda3/bin/python"
fi
if [ "$#" -eq 0 ]; then set -- expressions; fi
exec "${PYTHON:-python3}" -m swarmlab "$@"
