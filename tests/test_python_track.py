from contextlib import nullcontext
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from swarmlab import python_track as track
from swarmlab.integer_math import calculate, grade, parse


class IntegerTests(unittest.TestCase):
    def test_expressions(self):
        self.assertEqual(calculate(parse("`x + 3`"), 2), 5)
        self.assertEqual(calculate(parse("```python\nx + 3\n```"), 2), 5)
        self.assertEqual(calculate(parse("abs(-x) + 3 * 2 ** 2"), 5), 17)
        self.assertEqual(calculate(parse("0 if -1 <= x < 5 else 1 // x"), 0), 0)
        self.assertEqual(calculate(parse("min(9, max(x, 3))"), -1), 3)

    def test_unsupported_or_oversized_answers(self):
        for code in ("x.__class__", "open('file')", "min(x, 1, default=0)", "x[0]",
                     "x or 0", "1 / 1", "True", "x == 2", "x ** -2", "2 ** 100000",
                     "(2 ** 16) ** 16", "2 // 0", "0 if x else other()", "1+" * 300 + "1"):
            with self.subTest(code=code):
                row = grade(code, [(2, 1)])[0]
                self.assertFalse(row["pass"])
                self.assertIn("error", row)

    def test_one_error_does_not_stop_other_cases(self):
        rows = grade("4 // x", [(0, 0), (2, 2)])
        self.assertEqual([row["pass"] for row in rows], [False, True])


class PythonTrackTests(unittest.TestCase):
    def test_task_values_against_independent_formulas(self):
        formulas = {
            "parking": "min(1200, max(0, (x - 15 + 59) // 60) * 250)",
            "backoff": "min(90, 3 * 2 ** x)",
            "commission": "4 * x + 3 * max(0, x - 800)",
            "batches": "0 if x == 0 else (x + 11) // 12 + 1",
            "timezone": "((x + 330) // 60) % 24",
            "discount": "x if x < 2000 else x - min(500, 15 * x // 100)",
            "heartbeat": "45 - x % 45",
            "slices": "(x * 3 + 7) // 8 + x // 10",
        }
        self.assertEqual(set(formulas), set(track.TASKS))
        for name, task in track.TASKS.items():
            with self.subTest(name=name):
                self.assertEqual(len({x for x, _ in task.cases}), 7)
                self.assertTrue(all(t["pass"] for t in grade(formulas[name], task.cases)))

    def test_repair_prompt_uses_only_public_cases(self):
        task = track.TASKS["parking"]
        message = track.repair_message(task, {"code": "x", "examples": grade("x", task.examples)})
        self.assertIn('"input":76', message)
        self.assertNotIn('"input":255', message)
        self.assertNotIn("hidden", message)

    def test_collection_and_replay(self):
        answers = iter(("0", "45 - x % 45", "45 - x % 45"))
        def respond(model, message):
            return dict(output=next(answers), ms=1, tokens=10)
        with TemporaryDirectory() as directory, patch.dict(track.TASKS, {"heartbeat": track.TASKS["heartbeat"]}, clear=True), \
                patch.object(track.models, "serve", return_value=nullcontext()), patch.object(track, "ask", respond):
            folder = Path(directory)
            track.collect_drafts(folder)
            track.collect_repairs(folder)
            result = track.replay(folder)
            self.assertEqual(result["rows"][0]["path"], "Qwen → Llama")
            self.assertEqual(result["totals"]["Router"]["calls"], 2)
            self.assertEqual(result["totals"][track.QWEN]["solved"], 1)

    def test_archived_answers(self):
        saved = json.loads((track.ARCHIVE / "report.json").read_text())
        self.assertEqual(track.replay(), saved)
