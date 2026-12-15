import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import dashboard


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
