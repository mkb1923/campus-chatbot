import tempfile
import unittest
from importlib.util import find_spec
from pathlib import Path

if find_spec("flask") is None:
    raise unittest.SkipTest("Flask is not installed")

from src.matching import distance
from src.uskudar import INDEX
from src.webapp import create_app


class V8Tests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.client = create_app(db_path=Path(folder.name) / "uskudar.db", uskudar_mode=True).test_client()

    def ask(self, msg):
        return self.client.post("/api/chat", json=dict(message=msg, language="tr", state="", private=True)).json["reply"]

    def test_transposition(self):
        self.assertEqual(distance("final", "fianl"), 1)
        self.assertEqual(distance("ca", "abc"), 2)

    def test_scope(self):
        for q in ["2024 finaller ne zaman", "tıp devamsızlık", "bahar finalleri"]:
            r = self.ask(q)
            self.assertFalse(r["sources"])
            self.assertIn(r["category"], ["unverified", "clarification"])

    def test_multi(self):
        self.assertEqual(self.ask("transkript ve wifi")["intents"], ["transcript", "wifi"])

    def test_runtime(self):
        d = self.client.get("/api/diagnostics").json
        self.assertTrue(d["ready"])
        self.assertEqual(d["active_topics"], d["indexed_topics"])
        if d["model_ready"]:
            _, scores = INDEX.rank("staj belgeleri")
            self.assertGreater(max(scores.values()), 0.4)
            self.assertEqual(INDEX.matrix.shape[1], 384)
        else:
            self.assertTrue(d["model_issue"])
