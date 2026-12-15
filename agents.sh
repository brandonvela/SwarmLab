#!/bin/bash
set -eu
cd "$(dirname "$0")"
mkdir -p runs
export BATCH=$(mktemp -d ./runs/agents.XXXXXXXX)
echo "$BATCH"
MODEL=llama3.2 ./run.sh agents
MODEL=qwen3:8b ./run.sh agents
