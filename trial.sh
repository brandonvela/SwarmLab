#!/bin/bash
set -eu
cd "$(dirname "$0")"
mkdir -p runs
export EXTENDED=1 BATCH=$(mktemp -d ./runs/trial.XXXXXXXX)
exec > >(tee runs/trial.log) 2>&1
echo "$BATCH"
for model in llama3.2 qwen3:8b; do
 MODEL=$model ./run.sh suite
done
