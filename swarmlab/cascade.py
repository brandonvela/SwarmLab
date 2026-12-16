"""Start with Qwen. On a public failure, try an independent Llama draft before repair."""
import argparse
import json
from pathlib import Path
import tempfile
import time

from . import bench
from .models import serve
from .router import LLAMA, QWEN, load, passed, summarize


def collect(tasks, folder, compare=False):
    """Batch by model. In comparison mode also collect every Qwen-only repair."""
    history = {name: {} for name in tasks}

    def generate(model, names):
        if not names:
            return
        with serve(model):
            for name in names:
                row = bench.evaluate(model, name, tasks[name], allow_repair=compare and model == QWEN)
                history[name][model] = [a for a in (row["draft"], row["repair"]) if a]
                bench.save(folder / f"{model.replace(':', '-')}-{name}.json", row)

    generate(QWEN, list(tasks))
    failures = [n for n in tasks if not passed(history[n][QWEN][0])]
    generate(LLAMA, failures)
    if not compare:
        pending = [n for n in failures if not passed(history[n][LLAMA][0])]
        if pending:
            with serve(QWEN):
                for name in pending:
                    draft = history[name][QWEN][0]
                    repair = bench.repair_draft(QWEN, name, tasks[name], draft)
                    history[name][QWEN].append(repair)
                    bench.save(folder / f"qwen3-8b-{name}.json",
                               dict(name=name, model=QWEN, draft=draft, repair=repair))
    return history


def choose(pair):
    """Return only the calls charged to the policy, selected answer last."""
    qwen = pair[QWEN]
    if passed(qwen[0]):
        return [qwen[0]], "Qwen"
    llama = pair[LLAMA][0]
    if passed(llama):
        return [qwen[0], llama], "Qwen → Llama"
    if len(qwen) != 2:
        raise ValueError("Both drafts failed but the Qwen repair is missing")
    return [qwen[0], llama, qwen[1]], "Qwen → Llama → Qwen repair"


def report(history, paired=True):
    selected = []
    rows = []
    for name, pair in history.items():
        calls, path = choose(pair)
        selected.append(calls)
        row = dict(name=name, path=path, **summarize([calls]))
        if paired:
            baseline = pair[QWEN]
            if len(baseline) != (1 if passed(baseline[0]) else 2):
                raise ValueError(f"Incomplete Qwen baseline for {name}")
            row["baseline"] = summarize([baseline])
        rows.append(row)
    totals = {"Router": summarize(selected)}
    if paired:
        totals[QWEN] = summarize([pair[QWEN] for pair in history.values()])
    return dict(totals=totals, rows=rows)


def main(args):
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--live", action="store_true", help="Run only the selected calls")
    modes.add_argument("--compare", action="store_true", help="Also run Qwen-only repairs for comparison")
    parser.add_argument("names", nargs="*", help="Optional task names")
    options = parser.parse_args(args)
    tasks = bench.load_tasks()
    if set(options.names) - tasks.keys():
        parser.error("Choose from " + ", ".join(tasks))
    if options.names:
        tasks = {name: tasks[name] for name in options.names}
    if options.live or options.compare:
        folder = Path(tempfile.mkdtemp(prefix="cascade.", dir="runs"))
        print(folder, flush=True)
        start = time.monotonic()
        history = collect(tasks, folder, options.compare)
        result = report(history, paired=options.compare)
        result["collection_ms"] = round((time.monotonic() - start) * 1000)
        bench.save(folder / "report.json", result)
    else:
        result = report(load(tasks))
        bench.save(Path("runs/cascade.json"), result)
    print(json.dumps(result["totals"], indent=2))
    return 0
