"""Read-only, loopback-only monitor for SwarmLab trials."""
import json
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware

root = Path(__file__).resolve().parent
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])


@app.get("/")
def index():
    return FileResponse(root / "index.html")


@app.get("/app.js")
def bundle():
    return FileResponse(root / "runs/app.js", media_type="text/javascript")


@app.get("/api/trial")
def trial():
    runs = root / "runs"
    log = runs / "trial.log"
    batches = runs.glob("trial.*")
    batches = [p for p in batches if p.is_dir()]
    path = max(batches, key=lambda p: p.stat().st_mtime) if batches else root / "benchmarks/v04"
    events = log.read_text().splitlines() if log.exists() else []
    if not events or Path(events[0]).name != path.name:
        events = []
    rows = []
    for file in sorted(path.glob("*.json"), key=lambda f: f.stat().st_mtime):
        try:
            rows.append(json.loads(file.read_text()))
        except json.JSONDecodeError:
            continue
    return dict(id=path.name, events=events[1:], rows=rows)


@app.get("/api/agents")
def agents():
    folders = [p for p in (root / "runs").glob("agents.*") if p.is_dir()]
    path = max(folders, key=lambda p: p.stat().st_mtime) if folders else root / "benchmarks/v05"
    return [json.loads(file.read_text()) for file in sorted(path.glob("*.json"))]
