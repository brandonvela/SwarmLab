#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
command -v node >/dev/null || export PATH="/Applications/ChatGPT.app/Contents/Resources:$PATH"
export BASELINE=0
mkdir -p runs
batch=$(mktemp -d ./runs/bench.XXXXXXXX)
for model in qwen3:8b llama3.2; do
  status=0
  MODEL="$model" ./scripts/run.sh > "$batch/$model.log" || status=$?
  cat "$batch/$model.log"
  if [ "$status" -gt 1 ]; then exit "$status"; fi
  while read -r trace; do cp "$trace" "$batch/"; done < <(grep '^runs/.*\.json$' "$batch/$model.log")
done
python_bin=${PYTHON:-python3}
if [ -z "${PYTHON:-}" ] && [ -x "$HOME/anaconda3/bin/python" ]; then python_bin="$HOME/anaconda3/bin/python"; fi
"$python_bin" -m swarmlab.early_reports "$batch"
