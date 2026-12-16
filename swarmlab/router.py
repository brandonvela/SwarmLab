"""Estimate a route from similar public tasks, then escalate failed Llama drafts."""
import argparse
import json
from pathlib import Path
from statistics import mean
import tempfile
import time

from . import bench
from .models import serve

LLAMA, QWEN = "llama3.2", "qwen3:8b"
ARCHIVE = Path("benchmarks/v04")


def passed(attempt):
    return all(row["pass"] for row in attempt["examples"])


def shape(value):
    if isinstance(value, list):
        return "nested" if any(isinstance(v, (list, dict)) for v in value) else "array"
    return type(value).__name__


def features(task):
    spec, examples = task[:2]
    return len(spec), shape(examples[0][0])


def load(tasks, folder=ARCHIVE):
    history = {}
    for name in tasks:
        pair = {}
        for model in (LLAMA, QWEN):
            path = folder / f"{model.replace(':', '-')}-{name}.json"
            row = json.loads(path.read_text())
            if (row["model"], row["name"]) != (model, name):
                raise ValueError(f"Incorrect trace in {path}")
            pair[model] = [a for a in (row["draft"], row["repair"]) if a]
        history[name] = pair
    return history


def decide(name, tasks, history):
    """Leave the target out. Compare first-pass reliability and marginal inference time."""
    length, kind = features(tasks[name])

    def distance(other):
        size, group = features(tasks[other])
        return abs(size - length) + 60 * (group != kind), other

    peers = sorted((n for n in history if n != name), key=distance)[:5]
    if not peers:
        raise ValueError("Routing needs at least one independent reference task")
    llama = [history[n][LLAMA][0] for n in peers]
    qwen = [history[n][QWEN] for n in peers]
    hits = sum(map(passed, llama))
    q_hits = sum(passed(attempts[0]) for attempts in qwen)
    direct = mean(sum(a["ms"] for a in attempts) for attempts in qwen)
    cascade = mean(a["ms"] for a in llama) + (1 - hits / len(peers)) * direct
    cheap = cascade < direct and hits >= q_hits - 1
    return dict(first=LLAMA if cheap else QWEN, peers=peers, llama_hits=hits,
                qwen_hits=q_hits, direct_ms=round(direct), cascade_ms=round(cascade),
                input_shape=kind, spec_chars=length)


def summarize(groups):
    calls = [a for group in groups for a in group]
    final = [group[-1] for group in groups]
    return dict(solved=sum(passed(a) and all(t["pass"] for t in a["hidden"]) for a in final),
                hidden=sum(t["pass"] for a in final for t in a["hidden"]),
                checks=sum(len(a["hidden"]) for a in final), calls=len(calls),
                tokens=sum(a["tokens"] for a in calls), ms=sum(a["ms"] for a in calls))


def select(first, pair):
    if first == QWEN:
        return pair[QWEN]
    draft = pair[LLAMA][0]
    return [draft] if passed(draft) else [draft, *pair[QWEN]]


def report(tasks, history, plans, replay=True):
    rows, routed = [], []
    for name, plan in plans.items():
        calls = select(plan["first"], history[name])
        routed.append(calls)
        rows.append(dict(name=name, **plan, escalated=plan["first"] == LLAMA and len(calls) > 1,
                         **summarize([calls])))
    totals = {"Router": summarize(routed)}
    if replay:
        for model in (LLAMA, QWEN):
            totals[model] = summarize([history[n][model] for n in tasks])
        totals["Always Llama first"] = summarize([select(LLAMA, history[n]) for n in tasks])
    return dict(mode="replay" if replay else "live", totals=totals, rows=rows)


def live(tasks, plans, folder):
    """Run at most two server sessions. Save each completed model call group."""
    history = {name: {} for name in plans}
    pending = []
    for model in (LLAMA, QWEN):
        queue = [n for n, plan in plans.items() if plan["first"] == model]
        if model == QWEN:
            queue.extend(pending)
        if not queue:
            continue
        with serve(model):
            for name in queue:
                row = bench.evaluate(model, name, tasks[name], allow_repair=model == QWEN)
                bench.save(folder / f"{model.replace(':', '-')}-{name}.json", row)
                history[name][model] = [a for a in (row["draft"], row["repair"]) if a]
                if model == LLAMA and not passed(row["draft"]):
                    pending.append(name)
    return report(tasks, history, plans, replay=False)


def main(args):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="Run models instead of replaying recorded answers")
    parser.add_argument("names", nargs="*", help="Optional live task names")
    options = parser.parse_args(args)
    tasks = bench.bridge("extended")
    if options.names and (not options.live or set(options.names) - tasks.keys()):
        parser.error("Use --live with known tasks: " + ", ".join(tasks))
    history = load(tasks)
    plans = {n: decide(n, tasks, history) for n in options.names or tasks}
    if options.live:
        folder = Path(tempfile.mkdtemp(prefix="route.", dir="runs"))
        print(folder, flush=True)
        bench.save(folder / "plan.json", plans)
        start = time.monotonic()
        result = live(tasks, plans, folder)
        result["wall_ms"] = round((time.monotonic() - start) * 1000)
        bench.save(folder / "report.json", result)
    else:
        result = report(tasks, history, plans)
        bench.save(Path("runs/routing.json"), result)
    print(json.dumps(result["totals"], indent=2))
    return 0
