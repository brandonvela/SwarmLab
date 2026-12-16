"""Recheck an interrupted or failed generation and try a bounded repair offline."""
import argparse
import json
from pathlib import Path
import re
import subprocess

from .generate import Project, check


def repair_delete(source: str) -> str:
    """Return filter results directly instead of rebinding a const array."""
    return re.sub(
        r"(?m)^(\s*)tasks\s*=\s*tasks\.filter\(t\s*=>\s*t\.id\s*!==\s*id\);?",
        r"\1return tasks.filter(t => t.id !== id);",
        source,
        count=1,
    )


def recover(folder: Path) -> Path:
    trace = json.loads((folder / "trace.json").read_text())
    files = {key: (folder / f"{key}.js").read_text() for key in ("validation", "tasks")}
    before = check(files, trace["extra"])
    if not set(before["failed"]).intersection({"remove", "absent"}):
        raise ValueError("No deletion failure to repair")
    candidate = dict(files, tasks=repair_delete(files["tasks"]))
    after = check(candidate, trace["extra"])
    if after["failed"]:
        raise ValueError(f"Repair rejected: {after['failed']}")
    run = Project(trace["goal"], trace["model"])
    run.trace.update(trace)
    run.trace["before_recovery"] = before
    run.trace["final"] = after
    run.trace["steps"].append(dict(role="repair-python", output=candidate["tasks"], tokens=0, ms=0))
    for key, code in candidate.items():
        (run.folder / f"{key}.js").write_text(code)
    run.save("verified")
    subprocess.run(["node", "project/bridge.mjs", str(run.folder)], check=True)
    return run.folder


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    recover(parser.parse_args().folder)
