"""Paired Python model evaluation. Use the same public examples and routing rule as v0.9."""
import argparse
import json
from pathlib import Path
import tempfile

from . import bench, models
from .cascade import report
from .formulas import TASKS
from .integer_math import grade
from .router import summarize
from .router import QWEN, LLAMA, passed

SYSTEM = ("Return only a single Python expression using the integer variable x. "
          "Use only integer literals, + - * // % **, comparisons, parentheses, "
          "min, max, abs and Python conditional expressions (a if condition else b). "
          "Exponents must be between 0 and 16. No functions, imports, markdown or explanations.")
ARCHIVE = Path("benchmarks/v10")


def prompt(task):
    return task.instruction + " Examples (x, answer): " + repr(task.examples)


def ask(model, message):
    response = models.chat(model, SYSTEM, message, 120)
    print(model, response["output"][:120], flush=True)
    return response


def file_for(folder, model, name, repair=False):
    suffix = "-repair" if repair else ""
    return folder / f"{model.replace(':', '-')}-{name}{suffix}.json"


def read_attempt(path, task):
    raw = json.loads(path.read_text())
    code = raw["output"]
    return dict(code=code, examples=grade(code, task.examples), hidden=grade(code, task.hidden),
                ms=raw["ms"], tokens=raw["tokens"])


def repair_message(task, draft):
    failures = [row for row in draft["examples"] if not row["pass"]]
    return (prompt(task) + "\nFix this expression: " + draft["code"] +
            "\nPublic failures: " + bench.compact(failures))


def collect_drafts(folder):
    for model in (QWEN, LLAMA):
        with models.serve(model):
            for name, task in TASKS.items():
                bench.save(file_for(folder, model, name), ask(model, prompt(task)))


def collect_repairs(folder):
    """Collect Qwen's baseline even when the router would accept Llama."""
    pending = {}
    for name, task in TASKS.items():
        draft = read_attempt(file_for(folder, QWEN, name), task)
        if not passed(draft):
            pending[name] = repair_message(task, draft)
    if pending:
        with models.serve(QWEN):
            for name, message in pending.items():
                bench.save(file_for(folder, QWEN, name, True), ask(QWEN, message))


def replay(folder=ARCHIVE):
    """Recompute every score from the saved text, including unused baseline calls."""
    history = {}
    for name, task in TASKS.items():
        pair = {model: [read_attempt(file_for(folder, model, name), task)]
                for model in (QWEN, LLAMA)}
        if not passed(pair[QWEN][0]):
            pair[QWEN].append(read_attempt(file_for(folder, QWEN, name, True), task))
        history[name] = pair
    result = report(history)
    result["totals"]["Llama draft"] = summarize([pair[LLAMA] for pair in history.values()])
    for row in result["rows"]:
        name = row["name"]
        row["instruction"] = TASKS[name].instruction
        row["attempts"] = [
            dict(model=model, **attempt)
            for model, attempts in history[name].items() for attempt in attempts
        ]
    return result


def display(result, explain=None):
    print("SwarmLab 1.0  /  Python formulas")
    print(f"{'Policy':<16} {'Solved':>8} {'Hidden':>8} {'Calls':>7} {'Seconds':>9}")
    for policy, stats in result["totals"].items():
        solved = f"{stats['solved']}/{len(result['rows'])}"
        hidden = f"{stats['hidden']}/{stats['checks']}"
        print(f"{policy:<16} {solved:>8} {hidden:>8} {stats['calls']:>7} {stats['ms']/1000:>9.1f}")
    print("Recorded model request time excludes loading and grading.")
    for row in result["rows"]:
        if explain and row["name"] != explain:
            continue
        print(f"{row['name']:<14} {row['hidden']}/{row['checks']}  {row['path']}")
        if explain:
            print(row["instruction"])
            for attempt in row["attempts"]:
                print(attempt["model"], repr(attempt["code"]))
                for group in ("examples", "hidden"):
                    for test in attempt[group]:
                        if not test["pass"]:
                            actual = test.get("actual", test.get("error"))
                            print(f"  {group} x={test['input']} expected {test['expected']}, got {actual}")


def main(args):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--live", action="store_true", help="Run both local models and save new traces")
    mode.add_argument("--folder", type=Path, help="Regrade a prior live folder")
    parser.add_argument("--explain", choices=TASKS, help="Inspect every attempt on a task")
    parser.add_argument("--json", action="store_true", help="Print a machine-readable replay")
    options = parser.parse_args(args)
    if options.json and options.live:
        parser.error("Use --json with a replay. Live runs save report.json automatically.")
    folder = options.folder or ARCHIVE
    if options.live:
        Path("runs").mkdir(exist_ok=True)
        folder = Path(tempfile.mkdtemp(prefix="python.", dir="runs"))
        print(folder, flush=True)
        collect_drafts(folder)
        collect_repairs(folder)
    result = replay(folder)
    if options.live:
        bench.save(folder / "report.json", result)
    if options.json:
        print(json.dumps(result, indent=2))
    else:
        display(result, options.explain)
    return 0
