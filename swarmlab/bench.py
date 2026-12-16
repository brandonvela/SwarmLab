"""Benchmark orchestration. Only public examples can trigger repairs."""
import json
import re
import subprocess

from .models import chat

SYSTEM = ("Output raw JavaScript only. Write one self-contained function solve(input) "
          "returning the requested value. No imports, no markdown, no examples.")


def compact(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def bridge(op, **payload):
    result = subprocess.run(["node", "swarmlab/bridge.mjs"], check=True, timeout=30,
                            input=json.dumps(dict(op=op, **payload)), text=True, capture_output=True)
    return json.loads(result.stdout)


def grade(code, tests):
    return bridge("grade", code=code, tests=tests)


def save(path, result):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(result, indent=2) + "\n")
    temp.replace(path)


def evaluate(model, name, task, emit=print, *, allow_repair=True):
    spec, examples, hidden = task
    prompt = spec + " Examples [input, expected]: " + compact(examples)

    def attempt(message):
        result = chat(model, SYSTEM, message, 480)
        raw = result.pop("output")
        block = re.search(r"```(?:javascript|js)?\s*([\s\S]*?)```", raw, re.I)
        code = block[1] if block else raw
        return dict(result, code=code, examples=grade(code, examples))

    emit("draft", model, name)
    draft = attempt(prompt)
    failed = [row for row in draft["examples"] if not row["pass"]]
    repair = None
    if failed and allow_repair:
        emit("repair", model, name)
        repair = attempt(prompt + "\nFix this implementation:\n" + draft["code"]
                         + "\nPublic failures: " + compact(failed)[:500])
    scores = []
    for candidate in (draft, repair):
        if candidate:
            candidate["hidden"] = grade(candidate["code"], hidden)
            scores.append(sum(row["pass"] for row in candidate["hidden"]))
        else:
            scores.append("-")
    emit(model, name, *scores)
    return dict(name=name, model=model, draft=draft, repair=repair)


def suite(model, folder, extended, emit=print):
    for name, task in bridge("extended" if extended else "cases").items():
        result = evaluate(model, name, task, emit)
        save(folder / f"{model.replace(':', '-')}-{name}.json", result)
