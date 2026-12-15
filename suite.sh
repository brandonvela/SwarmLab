#!/bin/bash
set -eu
cd "$(dirname "$0")"
command -v node >/dev/null || export PATH="/Applications/ChatGPT.app/Contents/Resources:$PATH"
mkdir -p runs
export BATCH=$(mktemp -d ./runs/functions.XXXXXXXX)
echo "$BATCH"
for model in qwen3:8b llama3.2; do
 MODEL=$model ./run.sh suite
done
node results.mjs "$BATCH"
