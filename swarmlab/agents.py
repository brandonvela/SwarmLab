"""Llama proposes inputs. Qwen plans, codes, reviews and optionally repairs."""
import json
import re

from .bench import compact, grade, save
from .models import chat
from .tasks import REFERENCES, load_tasks

TASKS = ("dedupe", "words", "median")


def schema(name):
    item = (dict(type="string", maxLength=20) if name == "words" else
            dict(type="array", maxItems=5, items=dict(type="integer")))
    tests = dict(type="array", minItems=3, maxItems=3, items=item)
    return dict(type="json_schema", json_schema=dict(name="tests", schema=tests))


def labels(name, raw, examples):
    try:
        inputs = json.loads(raw)
    except ValueError:
        return []
    if not isinstance(inputs, list):
        return []
    seen = {compact(x) for x, _ in examples}
    accepted = []
    for x in inputs[:3]:
        if name == "words":
            valid = isinstance(x, str) and len(x) < 100
        else:
            valid = isinstance(x, list) and len(x) < 30 and all(
                type(n) is int and abs(n) < 10000 for n in x)
        if valid and compact(x) not in seen:
            accepted.append(x)
            seen.add(compact(x))
    return [[x, REFERENCES[name](x)] for x in accepted]


def run(model, folder):
    tasks = load_tasks()
    for name in TASKS:
        execute(model, folder, name, tasks[name])


def execute(model, folder, name, task):
    path = folder / f"{name}.json"
    tester = model == "llama3.2"
    trace = dict(name=name, steps=[]) if tester else json.loads(path.read_text())
    spec, examples, hidden = task
    context = spec if tester else spec + " One input per call. Examples [input,expected]: " + compact(examples)

    def record(stage):
        trace["stage"] = stage
        save(path, trace)
        print(model, name, stage, flush=True)

    def ask(role, message, cap=120):
        record(role)
        system = f"You are the {role}. Follow the requested output format exactly, without markdown."
        options = dict(response_format=schema(name)) if tester else {}
        result = chat(model, system, context + "\n" + message, cap, **options)
        output = re.sub(r"^```(?:javascript|js|json)?\s*|\s*```$", "", result["output"])
        trace["steps"].append(dict(role=role, model=model, output=output,
                                   ms=result["ms"], tokens=result["tokens"]))
        return output

    if tester:
        kind = "strings." if name == "words" else "arrays of integers."
        raw = ask("tester", "Propose three distinct short edge-case inputs, no answers. "
                  "Output only a JSON array of three " + kind)
        trace["tests"] = labels(name, raw, examples)
        record("queued")
        return

    plan = ask("planner", "Give an implementation plan and edge cases in under 40 words.")
    instruction = "Return only JavaScript function solve(input), no imports. Plan: " + plan
    draft = ask("coder", instruction, 360)
    visible = examples + trace["tests"]
    failures = [row for row in grade(draft, visible) if not row["pass"]]
    feedback = "\nFailures: " + compact(failures)[:400]
    verdict = ask("reviewer", "Review this code against the specification. Reply PASS or FIX "
                  "followed by one sentence.\n" + draft + feedback)
    code = draft
    if failures or verdict.upper().startswith("FIX"):
        patch = ask("repair", instruction + "\nFix this draft:\n" + draft +
                    "\nReview: " + verdict + feedback, 360)
        if all(row["pass"] for row in grade(patch, visible)):
            code = patch
    keys = {compact(x) for x, _ in hidden}
    trace.update(code=code, checks=grade(code, visible), before=grade(draft, hidden),
                 after=grade(code, hidden), overlap=sum(compact(x) in keys for x, _ in trace["tests"]))
    (folder / f"{name}.js.txt").write_text(code + "\n")
    record("complete")
