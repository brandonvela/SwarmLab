"""Exercise the cost accounting, baseline and actual model scheduling offline."""
from contextlib import nullcontext
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from swarmlab import cascade as c
from swarmlab.audit_routes import audit
from swarmlab.router import LLAMA, QWEN

DATA = Path("benchmarks/v09")


class CascadeTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tasks = c.bench.load_tasks()
        cls.history = c.load(cls.tasks)

    def test_replay_matches_recorded_answers(self):
        report = c.report(self.history)
        self.assertEqual(report, json.loads((DATA / "replay.json").read_text()))
        for key in ("hidden", "solved", "calls", "ms", "tokens"):
            self.assertEqual(report["totals"]["Router"][key], sum(row[key] for row in report["rows"]))

    def test_extra_inputs(self):
        self.assertEqual(audit(), json.loads((DATA / "extra-inputs.json").read_text()))

    def test_only_public_checks_drive_selection(self):
        for pair in self.history.values():
            public = {model: [dict(examples=a["examples"]) for a in attempts]
                      for model, attempts in pair.items()}
            self.assertEqual(c.choose(public)[1], c.choose(pair)[1])

    def test_live_batch_resumes_repair_only_when_both_fail(self):
        tasks = {k: self.tasks[k] for k in ("slug", "dedupe", "duration")}
        calls = []

        def answer(model, system, message, limit):
            name = next(n for n, task in tasks.items() if message.startswith(task[0]))
            repair = "Fix this implementation" in message
            calls.append((model, name, repair))
            expected = self.history[name][model][int(repair)]
            return dict(output=expected["code"], ms=expected["ms"],
                        tokens=expected["tokens"], finish=expected["finish"])

        with TemporaryDirectory() as folder, patch.object(c, "serve", return_value=nullcontext()) as serve, \
                patch.object(c.bench, "chat", side_effect=answer):
            history = c.collect(tasks, Path(folder))
            self.assertEqual([call.args[0] for call in serve.call_args_list], [QWEN, LLAMA, QWEN])
            self.assertEqual(calls, [(QWEN, n, False) for n in tasks] + [
                (LLAMA, "dedupe", False), (LLAMA, "duration", False), (QWEN, "duration", True)])
            result = c.report(history, paired=False)
            self.assertEqual(result["totals"]["Router"]["calls"], 6)
            self.assertEqual(result["totals"]["Router"]["solved"], 3)
            with self.assertRaises(ValueError):
                c.report(history)

    def test_missing_repair_is_an_error(self):
        pair = deepcopy(self.history["duration"])
        pair[QWEN].pop()
        with self.assertRaises(ValueError):
            c.choose(pair)

    def test_first_attempt_pass_needs_no_other_model(self):
        first = self.history["slug"][QWEN][0]
        self.assertEqual(c.choose({QWEN: [first]}), ([first], "Qwen"))

    def test_fresh_comparison_regrades_both_policies(self):
        folder = DATA / "live"
        saved = json.loads((folder / "report.json").read_text())
        history = {row["name"]: {} for row in saved["rows"]}
        for path in folder.glob("*-*.json"):
            record = json.loads(path.read_text())
            name, model = record["name"], record["model"]
            attempts = [a for a in (record["draft"], record["repair"]) if a]
            history[name][model] = attempts
            for attempt in attempts:
                for key, cases in zip(("examples", "hidden"), self.tasks[name][1:]):
                    self.assertEqual(c.bench.grade(attempt["code"], cases), attempt[key])
        for pair in history.values():
            self.assertEqual(LLAMA in pair, not c.passed(pair[QWEN][0]))
        self.assertEqual(c.report(history), saved)
