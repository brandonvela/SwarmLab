"""Re-grade archived traces and produce a readable comparison without a model."""
import argparse
from html import escape
import json
from pathlib import Path

from .bench import grade
from .router import LLAMA, QWEN, load, select, summarize
from .tasks import load_tasks


def verify_history(tasks, history):
    """Re-run every answer in QuickJS before trusting recorded scores."""
    for name, (_, examples, hidden) in tasks.items():
        for model, attempts in history[name].items():
            draft_failed = any(not t["pass"] for t in attempts[0]["examples"])
            if draft_failed != (len(attempts) == 2):
                raise ValueError(f"Unexpected repair for {name} by {model}")
            for attempt in attempts:
                for key, tests in (("examples", examples), ("hidden", hidden)):
                    actual = grade(attempt["code"], tests)
                    if json.dumps(actual, sort_keys=True) != json.dumps(attempt[key], sort_keys=True):
                        raise ValueError(f"Changed {key} for {name} by {model}")


def totals(groups):
    summary = summarize(groups)
    summary["draft"] = sum(t["pass"] for group in groups for t in group[0]["hidden"])
    return summary


def comparison(history):
    results = {model: totals([pair[model] for pair in history.values()]) for model in (LLAMA, QWEN)}
    results["simulatedFallback"] = totals([select(LLAMA, pair) for pair in history.values()])
    return results


def display(value):
    return escape(json.dumps(value, ensure_ascii=False))


def attempt_details(attempt, label):
    failures = []
    for check in attempt["examples"] + attempt["hidden"]:
        if check["pass"]:
            continue
        actual = check.get("actual", check.get("error"))
        failures.append(f'<p>Input {display(check["input"])}<br>Expected {display(check["expected"])}'
                        f'<br>Received {display(actual)}</p>')
    code = "\n".join(line.rstrip() for line in attempt["code"].splitlines())
    return (f'<details><summary>{label} · {attempt["ms"]/1000:.2f} s</summary>'
            f'<pre>{escape(code)}</pre>{"".join(failures)}</details>')


def task_panel(name, model, attempts):
    final = attempts[-1]
    score = sum(t["pass"] for t in final["hidden"])
    examples = sum(t["pass"] for t in final["examples"])
    details = "".join(attempt_details(a, label) for a, label in zip(attempts, ("Draft", "Repair")))
    if name == "intervals":
        # Added after inspecting the early trial. Keep it outside the original score.
        gap = [[1, 2], [3, 4]]
        result = grade(final["code"], [[gap, gap]])[0]
        status = "Passed" if result["pass"] else "Failed"
        details += f'<p>Extra gap test · {status} · {display(result.get("actual", result.get("error")))}</p>'
    return f"<section><small>{model}</small><h3>{score}/5 hidden · {examples}/2 examples</h3>{details}</section>"


def write_report(tasks, history, results, destination):
    cards = []
    for model in (LLAMA, QWEN):
        stats = results[model]
        percent = 100 * stats["hidden"] / stats["checks"]
        cards.append(f"""<section><small>{model}</small>
        <h2>{stats['hidden']}/{stats['checks']} <span>hidden checks</span></h2>
        <div class="bar"><div style="width:{percent}%"></div></div>
        <p>{stats['solved']}/{len(tasks)} tasks solved · {stats['draft']} checks before repair</p>
        {stats['ms']/1000:.1f} s · {stats['tokens']} tokens · {stats['calls']-len(tasks)} repairs</section>""")
    sections = []
    for name, (spec, _, _) in tasks.items():
        panels = "".join(task_panel(name, model, history[name][model]) for model in (LLAMA, QWEN))
        sections.append(f"<h2>{escape(name)}</h2><p>{escape(spec)}</p><main>{panels}</main>")
    template = Path("web/report.html").read_text()
    destination.write_text(template.replace("<!-- RESULTS -->", "<main>" + "".join(cards) +
                                           "</main>" + "".join(sections)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["replay", "results"])
    parser.add_argument("folder", nargs="?", type=Path)
    args = parser.parse_args()
    extended = args.mode == "replay"
    tasks = load_tasks(extended)
    source = args.folder or Path("benchmarks/v04" if extended else "benchmarks/v03")
    history = load(tasks, source)
    verify_history(tasks, history)
    results = comparison(history)
    if not extended:
        write_report(tasks, history, results, Path("docs/functions.html"))
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
