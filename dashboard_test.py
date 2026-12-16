import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import dashboard
from project.test_generate import GenerationTests
from swarmlab.test_backend import BackendTests
from swarmlab.test_router import RouterTests


class DashboardTest(unittest.TestCase):
    def test_live_and_partial_write(self):
        with tempfile.TemporaryDirectory() as d, patch.object(dashboard, "root", Path(d)):
            folder = Path(d, "runs", "trial.test")
            folder.mkdir(parents=True)
            (folder.parent / "trial.log").write_text("./runs/trial.test\ndraft llama3.2 slug\n")
            (folder / "valid.json").write_text(json.dumps({"name": "slug"}))
            (folder / "incomplete.json").write_text("{")
            self.assertEqual(dashboard.trial(), {
                "id": "trial.test", "events": ["draft llama3.2 slug"], "rows": [{"name": "slug"}]
            })

    def test_fallback(self):
        with tempfile.TemporaryDirectory() as d, patch.object(dashboard, "root", Path(d)):
            self.assertEqual(dashboard.trial()["id"], "v04")

    def test_project_progress_excludes_source_and_brief(self):
        with tempfile.TemporaryDirectory() as d, patch.object(dashboard, "root", Path(d)):
            self.assertIsNone(dashboard.project_status())
            folder = Path(d, "runs", "project.test")
            folder.mkdir(parents=True)
            trace = {"model": "qwen3:8b", "stage": "reviewer", "goal": "private",
                     "steps": [{"role": "planner", "output": "private", "ms": 50, "tokens": 10}]}
            (folder / "trace.json").write_text(json.dumps(trace))
            report = dashboard.project_status()
            self.assertEqual(report["stage"], "reviewer")
            self.assertNotIn("private", json.dumps(report))
