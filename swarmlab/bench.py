"""Benchmark orchestration. Only public examples can trigger repairs."""
import json
import re
import subprocess

from .models import chat
from .tasks import load_tasks

SYSTEM = ("Output raw JavaScript only. Write one self-contained function solve(input) "
          "returning the requested value. No imports, no markdown, no examples.")


def compact(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def grade(code, tests):
    """Send untrusted JavaScript to the resource-limited QuickJS runner."""
    result = subprocess.run(
        ["node", "sandbox/bridge.mjs"], input=json.dumps(dict(code=code, tests=tests)),
        text=True, capture_output=True, check=True, timeout=30,
    )
    return json.loads(result.stdout)


def save(path, result):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(result, indent=2) + "\n")
    temp.replace(path)


def attempt(model, message, examples):
    result = chat(model, SYSTEM, message, 480)
    raw = result.pop("output")
    block = re.search(r"```(?:javascript|js)?\s*([\s\S]*?)```", raw, re.I)
    code = block[1] if block else raw
    return dict(result, code=code, examples=grade(code, examples))


def prompt_for(task):
    spec, examples, _ = task
    return spec + " Examples [input, expected]: " + compact(examples)


def repair_draft(model, name, task, draft, emit=print):
    """Resume a failed attempt without paying for a duplicate first draft."""
    failed = [row for row in draft["examples"] if not row["pass"]]
    if not failed:
        raise ValueError("Repair requires a failed public example")
    emit("repair", model, name)
    message = (prompt_for(task) + "\nFix this implementation:\n" + draft["code"]
               + "\nPublic failures: " + compact(failed)[:500])
    repair = attempt(model, message, task[1])
    repair["hidden"] = grade(repair["code"], task[2])
    return repair


def evaluate(model, name, task, emit=print, *, allow_repair=True):
    emit("draft", model, name)
    draft = attempt(model, prompt_for(task), task[1])
    repair = None
    if allow_repair and any(not row["pass"] for row in draft["examples"]):
        repair = repair_draft(model, name, task, draft, emit)
    draft["hidden"] = grade(draft["code"], task[2])
    scores = []
    for candidate in (draft, repair):
        if candidate:
            scores.append(sum(row["pass"] for row in candidate["hidden"]))
        else:
            scores.append("-")
    emit(model, name, *scores)
    return dict(name=name, model=model, draft=draft, repair=repair)


def suite(model, folder, extended, emit=print):
    for name, task in load_tasks(extended).items():
        result = evaluate(model, name, task, emit)
        save(folder / f"{model.replace(':', '-')}-{name}.json", result)
