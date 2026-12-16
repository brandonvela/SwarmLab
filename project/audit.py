"""Re-grade a saved project against today's contract and summarize agent cost."""
import argparse
import json
from pathlib import Path

from .generate import check


def audit(folder: Path):
    trace = json.loads((folder / "trace.json").read_text())
    files = {key: (folder / f"{key}.js").read_text() for key in ("validation", "tasks")}
    current = check(files, trace["extra"])
    return {
        "model": trace["model"],
        "recorded": trace["stage"],
        "current": "failed" if current["failed"] else "verified",
        "failed": current["failed"],
        "passed": current["total"] - len(current["failed"]),
        "checks": current["total"],
        "repairs": sum(step["role"].startswith("repair-") for step in trace["steps"]),
        "tokens": sum(step["tokens"] for step in trace["steps"]),
        "inference_ms": sum(step["ms"] for step in trace["steps"]),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, nargs="?", default=Path("benchmarks/v06"))
    result = audit(parser.parse_args().folder)
    print(json.dumps(result, indent=2))
    raise SystemExit(int(bool(result["failed"])))
