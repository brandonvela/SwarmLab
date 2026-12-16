"""Render the two early numeric experiments from saved model responses."""
import argparse
from html import escape
import json
from pathlib import Path

from .expressions import TASKS
from .models import MODELS


def load(folder, model, name):
    prefix = model.replace(":", "-") + "-" + name + "-"
    files = sorted(folder.glob(prefix + "*.json")) or sorted(folder.glob(name + "-*.json"))
    if not files:
        raise FileNotFoundError(f"No trace for {model} on {name} in {folder}")
    record = json.loads(files[-1].read_text())
    spec, examples, hidden = TASKS[name]
    if record["name"] != name or record["spec"] != spec:
        raise ValueError(f"Task mismatch in {files[-1]}")
    for role in ("draft", "review"):
        attempt = record[role]
        if attempt.get("model", "llama3.2") != model:
            raise ValueError(f"Unexpected model in {files[-1]}")
        for key, tests in (("examples", examples), ("hidden", hidden)):
            if [[t["x"], t["expected"]] for t in attempt[key]] != tests:
                raise ValueError(f"Changed {key} in {files[-1]}")
    return record


def score(attempt):
    return sum(test["pass"] for test in attempt["hidden"])


def detail(label, attempt):
    checks = []
    for test in attempt["hidden"]:
        outcome = escape(str(test.get("error", test.get("actual"))))
        css = "" if test["pass"] else "bad fail"
        symbol = "✓" if test["pass"] else "×"
        checks.append(f'<div class="{css}">{symbol} Input {test["x"]} → {outcome} '
                      f'(expected {test["expected"]})</div>')
    return (f'<details><summary>{escape(label)}<b>{score(attempt)} / {len(checks)}</b></summary>'
            f'<code>{escape(str(attempt["expression"]))}</code>'
            f'<p>{attempt["ms"]} ms · {attempt["tokens"]} tokens</p>{"".join(checks)}</details>')


def review_study():
    labels = ("Coder", "Review with draft", "Independent retry on failure")
    totals = [0, 0, 0]
    sections = []
    for name in TASKS:
        baseline = load(Path("benchmarks/initial"), "llama3.2", name)
        retry = load(Path("benchmarks/retry"), "llama3.2", name)
        attempts = [retry["draft"], baseline["review"], retry["review"]]
        panels = []
        for index, attempt in enumerate(attempts):
            totals[index] += score(attempt)
            panels.append(detail(labels[index], attempt))
        sections.append(f'<section><h2>{name}</h2><p>{escape(retry["spec"])}</p>'
                        f'{"".join(panels)}</section>')
    checks = sum(len(task[2]) for task in TASKS.values())
    header = "".join(f"<div>{label}<b>{total}/{checks}</b></div>" for label, total in zip(labels, totals))
    return header + "".join(sections)


def model_panel(folder, model):
    records = [load(folder, model, name) for name in TASKS]
    reviews = [row["review"] for row in records]
    calls = [row[role] for row in records for role in ("draft", "review")]
    total = sum(len(a["hidden"]) for a in reviews)
    passed = sum(map(score, reviews))
    solved = sum(all(t["pass"] for t in a["examples"] + a["hidden"]) for a in reviews)
    elapsed = sum(a["ms"] for a in calls) / 1000
    tokens = sum(a["tokens"] for a in calls)
    details = []
    for row in records:
        details.append(f'<h3>{row["name"]}</h3><p>{escape(row["spec"])}</p>')
        details.extend(detail(role, row[role]) for role in ("draft", "review"))
    return (f'<section><h2>{model}</h2><strong>{passed}/{total}</strong> hidden checks after review'
            f'<div class="track"><div style="width:{100*passed/total}%"></div></div>'
            f'<p>{solved} of {len(records)} tasks solved · {elapsed:.2f} s · {tokens} tokens</p>'
            f'{"".join(details)}</section>')


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, nargs="?", default=Path("benchmarks/v02"))
    args = parser.parse_args()
    for template, output, content in [
        ("report", "report", review_study()),
        ("compare", "comparison", "".join(model_panel(args.folder, model) for model in MODELS)),
    ]:
        page = Path(f"web/{template}_early.html").read_text()
        Path(f"docs/{output}.html").write_text(page.replace("<!-- RESULTS -->", content))
