"""Run from the repository root with python -m swarmlab."""
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile

from . import agents, bench
from .models import MODELS, serve


def batch(mode):
    folder = Path(tempfile.mkdtemp(prefix=mode + ".", dir="runs"))
    print(folder, flush=True)
    log = Path("runs/trial.log") if mode == "trial" else None
    if log:
        log.write_text(str(folder) + "\n")

    def emit(*parts):
        print(*parts, flush=True)
        if log:
            with log.open("a") as stream:
                print(*parts, file=stream)

    for model in reversed(MODELS) if mode == "functions" else MODELS:
        with serve(model):
            if mode == "agents":
                agents.run(model, folder)
            else:
                bench.suite(model, folder, mode == "trial", emit)
    if mode == "functions":
        subprocess.run([sys.executable, "-m", "swarmlab.reports", "results", str(folder)], check=True)


def main(args):
    if not args or args[0] == "python":
        from .python_track import main as python_track
        return python_track(args[1:])
    if args[0] in ("-h", "--help"):
        print("python -m swarmlab [python | trial | cascade | route | agents | functions | project | expressions]")
        print("Default: replay Python results offline. Use python -m swarmlab python --help for options.")
        return 0
    if args[0] == "expressions":
        args = args[1:]
    Path("runs").mkdir(exist_ok=True)
    mode = args[0] if args else ""
    if mode == "cascade":
        from .cascade import main as cascade
        return cascade(args[1:])
    if mode == "route":
        from .router import main as route
        return route(args[1:])
    if mode in ("trial", "functions", "agents"):
        batch(mode)
        return 0
    model = os.environ.get("MODEL", "qwen3:8b" if mode == "project" else "llama3.2")
    if model not in MODELS:
        raise SystemExit("Supported models: " + ", ".join(MODELS))
    with serve(model):
        if mode == "project":
            from project.generate import Project, DEFAULT
            return 0 if Project(" ".join(args[1:]) or DEFAULT, model).build() else 1
        if mode == "suite":
            bench.suite(model, Path(os.environ["BATCH"]), bool(os.getenv("EXTENDED")))
            return 0
        from .expressions import trial
        return trial(model, args)


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, signal.default_int_handler)
    sys.exit(main(sys.argv[1:]))
