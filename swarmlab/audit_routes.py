"""Score already-selected programs on additional inputs. No inference or routing feedback."""
from copy import deepcopy
import json
from pathlib import Path

from . import bench
from .cascade import choose
from .router import load, QWEN
from .tasks import REFERENCES, load_tasks


def extra_inputs():
    arrays = [[8, 8, -4, 8], [42], [7, 7], [4, -2, 9, 4, -2, 9], [3, 0, 3, -1, 3]]
    text = ["  A a A  ", "Red\nBLUE red", "hi-there you", "\t \n", "ONE\tTwo\tONE"]
    return {
        **{key: arrays for key in ("dedupe", "median", "runs", "balances", "singleton")},
        **{key: text for key in ("words", "initials", "slug")},
        "intervals": [[[3, 7], [1, 2]], [[5, 8], [8, 11]], [[-3, -2], [-1, 2]],
                      [[1, 6], [2, 3], [6, 7]], [[9, 9]]],
        "inventory": [[{"sku": key, "qty": 7}, {"sku": key, "qty": -7}]
                      for key in ("item", "00", "3", "toString", "SKU-A")],
        "versions": [["1.2.3", "1.2"], ["0", "0.0.0"], ["2.99", "2.100"],
                     ["4.02", "4.2"], ["1.7.0", "1.6.9"]],
        "windows": [dict(values=a, k=i+1) for i, a in enumerate(arrays)],
        "path": ["/a/./x/../c", "/././", "/../../..", "//home//docs", "/.../../a"],
        "duration": [1, 60, 3598, 86399, 360061],
        "brackets": ["abc", "[{()}]", "([", "{x[y]}", "(a]"],
        "chunks": [dict(items=a, size=i+1) for i, a in enumerate(arrays)],
        "rotate": [dict(items=a, k=k) for a, k in zip(arrays, [0, 4, 1, 8, 3])],
        "intersection": [[a, [8, 7, 4, -1]] for a in arrays],
        "pagination": [[0, 7], [7, 7], [18, 4], [999, 100], [1, 1]],
        "ipv4": ["127.0.0.1", "01.2.3.4", "10.10.10.10", "1.2.3.4.5", "-1.0.0.0"],
    }


def audit():
    tasks = load_tasks()
    history = load(tasks)
    selected = {name: choose(pair)[0][-1] for name, pair in history.items()}
    probes = extra_inputs()
    rows = []
    for name, (_, examples, hidden) in tasks.items():
        inputs = probes[name]
        original = [x for x, _ in examples + hidden]
        if any(x in original for x in inputs) or len(set(map(bench.compact, inputs))) != 5:
            raise ValueError(f"Repeated input for {name}")
        cases = [[x, REFERENCES[name](deepcopy(x))] for x in inputs]
        scores = {}
        for policy, answer in (("Router", selected[name]), (QWEN, history[name][QWEN][-1])):
            scores[policy] = sum(t["pass"] for t in bench.grade(answer["code"], cases))
        rows.append(dict(name=name, scores=scores))
    totals = {key: sum(row["scores"][key] for row in rows) for key in ("Router", QWEN)}
    return dict(totals=totals, checks=5 * len(rows), rows=rows)


if __name__ == "__main__":
    result = audit()
    Path("runs").mkdir(exist_ok=True)
    bench.save(Path("runs/extra-inputs.json"), result)
    print(json.dumps(result["totals"]))
