"""Routing decisions must be independent of the target answer and all hidden checks."""
from contextlib import nullcontext
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from swarmlab import router as r


class RouterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tasks = r.bench.load_tasks()
        cls.history = r.load(cls.tasks)
        cls.plans = {n: r.decide(n, cls.tasks, cls.history) for n in cls.tasks}

    def test_leave_one_out_without_hidden_scores(self):
        history = deepcopy(self.history)
        for models in history.values():
            for attempts in models.values():
                for attempt in attempts:
                    del attempt["hidden"]
        public = {n: task[:2] for n, task in self.tasks.items()}
        for name in self.tasks:
            peers = {k: v for k, v in history.items() if k != name}
            self.assertEqual(r.decide(name, public, peers), self.plans[name])
            self.assertNotIn(name, self.plans[name]["peers"])

    def test_reproducible_totals(self):
        report = r.report(self.tasks, self.history, self.plans)
        self.assertEqual(report, json.loads(Path("benchmarks/v08/replay.json").read_text()))
        for metric in ("solved", "hidden", "checks", "calls", "ms", "tokens"):
            self.assertEqual(sum(row[metric] for row in report["rows"]), report["totals"]["Router"][metric])

    def test_expensive_llama_goes_direct(self):
        history = deepcopy(self.history)
        for pair in history.values():
            pair[r.LLAMA][0]["ms"] = 999999
        self.assertEqual(r.decide("median", self.tasks, history)["first"], r.QWEN)

    def test_live_queue_skips_llama_repairs(self):
        def evaluate(model, name, task, *, allow_repair):
            self.assertEqual(allow_repair, model == r.QWEN)
            attempts = self.history[name][model]
            return dict(draft=attempts[0], repair=attempts[1] if allow_repair and len(attempts)>1 else None)

        plans = {n: self.plans[n] for n in ("singleton", "median", "slug")}
        with TemporaryDirectory() as folder, patch.object(r, "serve", return_value=nullcontext()) as server, \
                patch.object(r.bench, "evaluate", side_effect=evaluate):
            result = r.live(self.tasks, plans, Path(folder))
            self.assertEqual([c.args[0] for c in server.call_args_list], [r.LLAMA, r.QWEN])
            self.assertEqual([row["escalated"] for row in result["rows"]], [False, True, False])
            self.assertFalse(Path(folder, "qwen3-8b-singleton.json").exists())
            self.assertFalse(Path(folder, "llama3.2-slug.json").exists())

    def test_recorded_live_calls(self):
        folder = Path("benchmarks/v08/live")
        archived = json.loads((folder / "report.json").read_text())
        self.assertGreater(archived.pop("wall_ms"), 0)
        plans = {row["name"]: self.plans[row["name"]] for row in archived["rows"]}
        self.assertEqual(plans, json.loads((folder / "plan.json").read_text()))
        history = {name: {} for name in plans}
        for path in folder.glob("*-*.json"):
            record = json.loads(path.read_text())
            name, model = record["name"], record["model"]
            attempts = [a for a in (record["draft"], record["repair"]) if a]
            if model == r.LLAMA:
                self.assertEqual(len(attempts), 1)
            for attempt in attempts:
                for key, cases in zip(("examples", "hidden"), self.tasks[name][1:]):
                    self.assertEqual(r.bench.grade(attempt["code"], cases), attempt[key])
            history[name][model] = attempts
        self.assertEqual(r.report(self.tasks, history, plans, replay=False), archived)
