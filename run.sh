#!/bin/bash
set -eu
cd "$(dirname "$0")"
command -v node >/dev/null || export PATH="/Applications/ChatGPT.app/Contents/Resources:$PATH"
export MODEL=${MODEL:-llama3.2}
case "$MODEL" in
  llama3.2) export TAG=llama3.2/latest ;;
  qwen3:8b) export TAG=qwen3/8b ;;
  *) echo "Use MODEL=llama3.2 or MODEL=qwen3:8b"; exit 2 ;;
esac
model=$(node -e 'const fs=require("node:fs"),p=process.env.HOME+"/.ollama/models/"; console.log(p+"blobs/"+JSON.parse(fs.readFileSync(p+"manifests/registry.ollama.ai/library/"+process.env.TAG)).layers.find(x=>x.mediaType.endsWith(".model")).digest.replace(":","-"))')
mkdir -p runs
if curl -s -o /dev/null http://127.0.0.1:18472/health; then echo 'Port 18472 in use'; exit 2; fi
/Applications/Ollama.app/Contents/Resources/llama-server --model "$model" --device none -ngl 0 -nkvo --no-op-offload --reasoning off --offline -c 2048 -np 1 --host 127.0.0.1 --port 18472 --no-webui >runs/server.log 2>&1 &
pid=$!
trap 'kill "$pid" 2>/dev/null || true; wait "$pid" || true' EXIT
for i in {1..90}; do
  kill -0 "$pid" || { tail runs/server.log; exit 2; }
  if curl -fs http://127.0.0.1:18472/health >/dev/null; then
    export CPU=1
    if [ "${1:-}" = project ]; then
      shift
      python_bin=${PYTHON:-python3}
      if [ -z "${PYTHON:-}" ] && [ -x "$HOME/anaconda3/bin/python" ]; then
        python_bin="$HOME/anaconda3/bin/python"
      fi
      "$python_bin" -m project.generate "$@"
      exit
    fi
    if [ "${1:-}" = agents ]; then node agents.mjs; exit; fi
    if [ "${1:-}" = suite ]; then node suite.mjs; exit; fi
    if [ "$#" = 0 ]; then set -- shipping overtime clamp; fi
    status=0
    for t in "$@"; do node lab.mjs "$t" || status=1; done
    exit "$status"
  fi
  sleep 1
done
echo "Model startup timed out"; exit 2
