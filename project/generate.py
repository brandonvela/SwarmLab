"""Plan, generate and verify a local task project without executing model code in Python."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
from urllib.request import Request, urlopen

DEFAULT = "Build a task manager with a persistent REST API. Reject blank titles. Support creating, listing, completing and deleting tasks."
CONTRACTS = {
    "validation": "Define function normalize(value). For strings, trim and return the trimmed string with case unchanged if length is 1 through 100. Otherwise return null. Never lowercase.",
    "tasks": """Define function apply(input) returning an array. input contains tasks (an array), action, id, title and done.
For 'create', use normalize(input.title) from validation.js. If non-null append {id:input.id,title:normalizedTitle,done:false}. Never compute a new id.
For 'update', map the array setting done to input.done only for the matching id.
For 'delete', directly return input.tasks.filter(t=>t.id!==input.id).
For other actions, invalid titles or missing matches return the unchanged array. Preserve order. Never redefine normalize.""",
}


def check(files, extra):
    result = subprocess.run(
        ["node", "project/bridge.mjs"], input=json.dumps(dict(files=files, extra=extra)),
        text=True, capture_output=True, check=True, timeout=30,
    )
    return json.loads(result.stdout)


def probes(raw):
    try:
        values = json.loads(raw)
    except ValueError:
        return []
    return values[:5] if isinstance(values, list) else []


class Project:
    def __init__(self, goal, model):
        if not goal.strip() or len(goal) > 500:
            raise ValueError("Brief must contain 1–500 characters")
        self.folder = Path(tempfile.mkdtemp(prefix="project.", dir="runs"))
        self.trace = dict(goal=goal, model=model, steps=[])

    def save(self, stage):
        self.trace["stage"] = stage
        tmp = self.folder / "trace.tmp"
        tmp.write_text(json.dumps(self.trace, indent=2) + "\n")
        tmp.replace(self.folder / "trace.json")
        print(self.folder, stage, flush=True)

    def ask(self, role, prompt, limit):
        self.save(role)
        started = time.monotonic()
        payload = dict(model=self.trace["model"], temperature=0, max_tokens=limit, messages=[
            dict(role="system", content=f"You are the {role}. Follow the fixed contract. No markdown."),
            dict(role="user", content=self.trace["goal"] + "\n" + prompt),
        ])
        request = Request("http://127.0.0.1:18472/v1/chat/completions", json.dumps(payload).encode(),
                          {"Content-Type": "application/json"})
        with urlopen(request, timeout=180) as response:
            data = json.load(response)
        raw = data["choices"][0]["message"]["content"].strip()
        output = re.sub(r"^```(?:javascript|js|json)?\s*|\s*```$", "", raw)
        self.trace["steps"].append(dict(role=role, output=output, tokens=data["usage"]["total_tokens"],
                                        ms=round((time.monotonic()-started)*1000)))
        return output

    def build(self):
        plan = self.ask("planner", "Describe two pure JavaScript functions: trim titles preserving case, then update a task list using supplied IDs. SQLite and HTTP are provided. Under 40 words.", 90)
        instruction = "Return only the requested JS function declaration. No imports or exports."
        files = {key: self.ask("coder-"+key, plan+"\n"+spec+"\n"+instruction, 380)
                 for key, spec in CONTRACTS.items()}
        extra = probes(self.ask("tester", "Output a JSON array of five title inputs including nonstrings and blanks. Values only.", 100))
        self.trace["extra"] = extra
        result = self.trace["first"] = check(files, extra)
        review = self.ask("reviewer", "\n".join([*CONTRACTS.values(), *files.values(),
                          "Review these failures or say PASS: "+str(result["failed"])]), 120)
        for key, spec in CONTRACTS.items():
            if not result["failed"]:
                break
            if key == "validation" and not any(t.startswith("title") for t in result["failed"]):
                continue
            patch = self.ask("repair-"+key, "\n".join([spec, files[key], review, str(result["failed"]), instruction]), 400)
            candidate = {**files, key: patch}
            updated = check(candidate, extra)
            if set(updated["failed"]) < set(result["failed"]):
                files, result = candidate, updated
        self.trace["final"] = result
        for key, source in files.items():
            (self.folder / (key+".js")).write_text(source+"\n")
        if result["failed"]:
            self.save("failed")
            return False
        self.save("verified")
        subprocess.run(["node", "project/bridge.mjs", str(self.folder)], check=True)
        return True


if __name__ == "__main__":
    Path("runs").mkdir(exist_ok=True)
    project = Project(" ".join(sys.argv[1:]) or DEFAULT, os.environ["MODEL"])
    sys.exit(0 if project.build() else 1)
