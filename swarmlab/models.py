"""Manage one local CPU model at a time."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import time
from urllib.request import Request, urlopen

MODELS = {"llama3.2": "llama3.2/latest", "qwen3:8b": "qwen3/8b"}
SERVER = "/Applications/Ollama.app/Contents/Resources/llama-server"
URL = "http://127.0.0.1:18472"


def weights(model, root=None):
    root = root or Path(os.getenv("OLLAMA_MODELS", Path.home() / ".ollama/models"))
    manifest = root / "manifests/registry.ollama.ai/library" / MODELS[model]
    for layer in json.loads(manifest.read_text())["layers"]:
        digest = layer["digest"]
        if layer["mediaType"].endswith(".model") and re.fullmatch("sha256:[0-9a-f]{64}", digest):
            blob = root / "blobs" / digest.replace(":", "-")
            if not blob.is_file():
                raise FileNotFoundError(blob)
            return blob
    raise ValueError(f"Missing model layer in {manifest}")


@contextmanager
def serve(model):
    blob = weights(model)
    with socket.socket() as probe:
        if probe.connect_ex(("127.0.0.1", 18472)) == 0:
            raise RuntimeError("Port 18472 already in use")
    command = [os.getenv("LLAMA_SERVER", SERVER), "--model", str(blob),
               "--device", "none", "-ngl", "0", "-nkvo", "--no-op-offload",
               "--reasoning", "off", "--offline", "-c", "2048", "-np", "1",
               "--host", "127.0.0.1", "--port", "18472", "--no-webui"]
    Path("runs").mkdir(exist_ok=True)
    with open("runs/server.log", "w") as log:
        process = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT)
        try:
            deadline = time.monotonic() + 90
            while time.monotonic() < deadline:
                if process.poll() is not None:
                    raise RuntimeError("Server exited, check runs/server.log")
                try:
                    with urlopen(URL + "/health", timeout=2) as response:
                        if response.status == 200:
                            break
                except OSError:
                    pass
                time.sleep(1)
            else:
                raise TimeoutError("Model startup exceeded 90 seconds")
            yield
        finally:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


def chat(model, system, prompt, limit, **options):
    payload = dict(model=model, temperature=0, max_tokens=limit, messages=[
        dict(role="system", content=system), dict(role="user", content=prompt)
    ], **options)
    request = Request(URL + "/v1/chat/completions", json.dumps(payload).encode(),
                      {"Content-Type": "application/json"})
    started = time.monotonic()
    with urlopen(request, timeout=180) as response:
        data = json.load(response)
    choice = data["choices"][0]
    return dict(output=choice["message"]["content"].strip(), finish=choice.get("finish_reason"),
                tokens=data["usage"]["total_tokens"], ms=round((time.monotonic()-started)*1000))
