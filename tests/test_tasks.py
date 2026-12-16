import json
import unittest

from swarmlab.tasks import DATA, REFERENCES, load_tasks


class TaskTests(unittest.TestCase):
    def test_frozen_expected_answers(self):
        tasks = load_tasks()
        self.assertEqual(set(tasks), set(REFERENCES))
        self.assertEqual(len(tasks), 20)
        for suite in (tasks, load_tasks(False)):
            for name, (_, examples, hidden) in suite.items():
                with self.subTest(task=name):
                    self.assertEqual((len(examples), len(hidden)), (2, 5))
                    inputs = {json.dumps(x) for x, _ in examples + hidden}
                    self.assertEqual(len(inputs), 7)
                    for x, expected in examples + hidden:
                        self.assertEqual(REFERENCES[name](x), expected)

    def test_generated_labels(self):
        for file in (DATA / "v05").glob("*.json"):
            trace = json.loads(file.read_text())
            for value, expected in trace["tests"]:
                self.assertEqual(REFERENCES[trace["name"]](value), expected)

    def test_gap_stays_disjoint(self):
        pairs = [[1, 2], [3, 4]]
        self.assertEqual(REFERENCES["intervals"](pairs), pairs)
