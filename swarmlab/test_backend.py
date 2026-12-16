"""Exercise the Python pipeline offline using recorded model responses."""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from . import agents, bench, models


class BackendTests(unittest.TestCase):
    def test_recorded_trials(self):
        tasks = bench.bridge("extended")
        self.assertEqual(len(tasks), 20)
        for model in models.MODELS:
            for name, task in tasks.items():
                with self.subTest(model=model, name=name):
                    file = Path("benchmarks/v04") / f"{model.replace(':', '-')}-{name}.json"
                    archived = json.loads(file.read_text())
                    replies = [dict(output=a["code"], ms=a["ms"], tokens=a["tokens"], finish=a["finish"])
                               for a in (archived["draft"], archived["repair"]) if a]
                    with patch.object(bench, "chat", side_effect=replies):
                        current = bench.evaluate(model, name, task, lambda *args: None)
                    self.assertEqual(current, archived)

    def test_recorded_agents(self):
        with TemporaryDirectory() as directory, redirect_stdout(StringIO()):
            tasks = bench.bridge("extended")
            for name in agents.TASKS:
                archived = json.loads(Path(f"benchmarks/v05/{name}.json").read_text())
                with patch.object(agents, "chat", side_effect=archived["steps"]):
                    for model in models.MODELS:
                        agents.execute(model, Path(directory), name, tasks[name])
                actual = json.loads(Path(directory, name + ".json").read_text())
                self.assertEqual(actual, archived)

    def test_hidden_never_enters_repair(self):
        task = ("Echo input", [[1, 1]], [["private-example", "private-example"]])
        replies = [dict(output="function solve(x){return 0}"),
                   dict(output="function solve(x){return x}")]
        with patch.object(bench, "chat", side_effect=replies) as chat:
            result = bench.evaluate("fixture", "echo", task)
        self.assertNotIn("private-example", str(chat.call_args_list))
        self.assertTrue(result["repair"]["hidden"][0]["pass"])

    def test_failure_closes_owned_server(self):
        with patch.object(models, "weights", return_value="model"), patch("builtins.open"), \
                patch.object(models.socket, "socket") as socket, patch.object(models, "urlopen") as get, \
                patch.object(models.subprocess, "Popen") as spawn:
            socket.return_value.__enter__.return_value.connect_ex.return_value = 1
            get.return_value.__enter__.return_value.status = 200
            spawn.return_value.poll.return_value = None
            with self.assertRaisesRegex(RuntimeError, "fixture"):
                with models.serve("fixture"):
                    raise RuntimeError("fixture")
            spawn.return_value.terminate.assert_called_once()
            spawn.return_value.wait.assert_called_once()

    def test_reject_bad_inputs(self):
        self.assertEqual(agents.labels("median", "[[true],[10000],[1]]", [[[1], 1]]), [])
