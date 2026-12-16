import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from project.generate import Project, probes, check


class GenerationTests(unittest.TestCase):
    def test_reject_empty_or_long_brief(self):
        for text in [" ", "x" * 501]:
            with self.assertRaises(ValueError):
                Project(text, "qwen3:8b")

    def test_probes_are_bounded(self):
        self.assertEqual(probes("null"), [])
        self.assertEqual(probes("broken"), [])
        self.assertEqual(len(probes("[0,1,2,3,4,5]")), 5)

    def test_regression_gate(self):
        folder = Path("benchmarks/v06/initial")
        files = {key: (folder / (key + ".js")).read_text() for key in ("validation", "tasks")}
        self.assertIn("create", check(files, [])["failed"])

    def test_failure_blocks_export(self):
        with tempfile.TemporaryDirectory() as folder:
            with patch("project.generate.tempfile.mkdtemp", return_value=folder):
                run = Project("Tasks", "fixture")
            with patch.object(run, "ask", return_value="invalid code"):
                self.assertFalse(run.build())
            report = json.loads((Path(folder) / "trace.json").read_text())
            self.assertEqual(report["stage"], "failed")
            self.assertFalse((Path(folder) / "package.json").exists())

    def test_delete_repair_is_idempotent(self):
        from project.recover import repair_delete
        source = "tasks = tasks.filter(t => t.id !== id);"
        fixed = repair_delete(source)
        self.assertEqual(fixed, "return tasks.filter(t => t.id !== id);")
        self.assertEqual(repair_delete(fixed), fixed)
