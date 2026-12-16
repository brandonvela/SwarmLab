"""Reproduce the original numeric-expression review experiment."""
import json
import os
from pathlib import Path
import subprocess
import time

from .bench import compact, save
from .models import chat
from .tasks import DATA

TASKS = json.loads((DATA / "expressions.json").read_text())
SYSTEM = ('Output only JSON: {"expression":"x + 1","reason":"short explanation"}. '
          'Write a single JavaScript numeric expression using x, numbers, arithmetic, '
          'comparisons and ternary ?: only. No functions, Math, assignments or Markdown.')


def score(expression, tests):
    result = subprocess.run(
        ["node", "sandbox/expressions.mjs"], text=True, capture_output=True, check=True,
        input=json.dumps(dict(expression=expression, tests=tests)), timeout=10,
    )
    return json.loads(result.stdout)


def ask(model, prompt):
    response = chat(model, SYSTEM, prompt, 160, response_format={"type": "json_object"})
    raw = response["output"]
    try:
        answer = json.loads(raw)
    except ValueError:
        answer = {}
    if not isinstance(answer, dict):
        answer = {}
    return dict(expression=answer.get("expression", ""), reason=answer.get("reason", "Invalid JSON"),
                raw=raw, model=model, ms=response["ms"], tokens=response["tokens"])


def run(name, agent, baseline=False):
    spec, examples, hidden = TASKS[name]
    prompt = spec + " Input x. Examples [x,expected]: " + compact(examples)
    draft = agent("Coder: " + prompt)
    feedback = score(draft["expression"], examples)
    if not baseline and any(not test["pass"] for test in feedback):
        review_prompt = ("Reviewer: The first implementation failed. Derive a fresh piecewise formula. "
                         "Use x < lower ? value : x > upper ? value : value with numeric constants "
                         "as appropriate. Check the input inside and outside each boundary. " + prompt)
    else:
        review_prompt = ("Reviewer: " + prompt + " Candidate: " + compact(draft["expression"]) +
                         " Example results: " + compact(feedback) +
                         " Check boundaries. Return the corrected expression or keep it unchanged if correct.")
    review = agent(review_prompt)
    draft["examples"] = feedback
    review["examples"] = score(review["expression"], examples)
    for attempt in (draft, review):
        attempt["hidden"] = score(attempt["expression"], hidden)
    return dict(name=name, spec=spec, draft=draft, review=review)


def trial(model, names):
    failed = False
    for name in names or TASKS:
        if name not in TASKS:
            raise ValueError("Choose from " + ", ".join(TASKS))
        result = run(name, lambda prompt: ask(model, prompt), os.getenv("BASELINE") == "1")
        path = Path("runs") / f"{model.replace(':', '-')}-{name}-{time.time_ns() // 1000000}.json"
        save(path, result)
        for role in ("draft", "review"):
            attempt = result[role]
            correct = sum(row["pass"] for row in attempt["hidden"])
            print(role, attempt["expression"], f'{correct}/{len(attempt["hidden"])} hidden tests',
                  attempt["ms"], "ms", attempt["tokens"], "tokens")
        print(path)
        review = result["review"]
        if not all(row["pass"] for row in review["examples"] + review["hidden"]):
            failed = True
    return int(failed)
