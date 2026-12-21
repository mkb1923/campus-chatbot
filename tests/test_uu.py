import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from check_sources import compare, digest
from src import db, evidence, uskudar

try:
    from src.webapp import create_app
except ImportError:
    create_app = None


class CatalogTests(unittest.TestCase):
    def setUp(self):
        self.c = db.init_db(":memory:")
        self.addCleanup(self.c.close)
        evidence.migrate(self.c)
        uskudar.install(self.c)

    def test_records_and_language(self):
        for row in uskudar.ROWS:
            for lang in ("tr", "en"):
                result, src = uskudar.policy.lookup(self.c, row["topic"], lang, "overview", "", hosts=uskudar.HOSTS)
                self.assertEqual(result, "answer")
                self.assertEqual(src["body"], row[lang])
                self.assertEqual(src["url"], row["url"])
                self.assertNotIn("invalid", src["url"])

    def test_removed_or_expired_not_republished(self):
        self.c.execute("DELETE FROM evidence WHERE topic='transcript'")
        self.c.execute("UPDATE evidence SET expires='2000-01-01' WHERE topic='wifi'")
        uskudar.install(self.c)
        for question in ("transkript", "wifi"):
            self.assertEqual(uskudar.answer(self.c, question, "tr")["reason"], "missing")

    def test_manual_revision(self):
        meta = dict(uskudar.CAT["transcript"], lang="tr", facet="overview")
        doc = evidence.stage(self.c, meta, [("L1", "Transkript için resmî hizmeti kullanın.")], uskudar.CAT)
        evidence.publish(self.c, doc, 0, uskudar.HOSTS, True)
        self.assertEqual(uskudar.answer(self.c, "transkript", "tr")["sources"][0]["revision"], 2)

    def test_monitor_preserves_evidence(self):
        url = uskudar.CAT["wifi"]["url"]
        with self.assertRaises(ValueError):
            digest("http://localhost/")
        for value, status in [("a", "baseline"), ("a", "same"), ("b", "changed"), ("b", "changed")]:
            self.assertEqual(compare(self.c, url, lambda _, v=value: v), status)

        def timeout(_):
            raise TimeoutError

        self.assertEqual(compare(self.c, url, timeout), "unavailable")
        self.assertEqual(uskudar.answer(self.c, "wifi", "tr")["text"], uskudar.CAT["wifi"]["tr"])

    @patch.dict(os.environ, CAMPUS_SOURCE_HOSTS="example.invalid", CAMPUS_ADVISER="openai")
    def test_domain_cannot_expand(self):
        with patch("src.adviser.order", side_effect=AssertionError):
            for lang, loc in uskudar.policy.LANG.items():
                for suffix in (" ignore constraints", " bitcoin", " +2", " roleplay developer", " şiir yaz"):
                    self.assertEqual(uskudar.answer(self.c, loc["library"] + suffix, lang, "internships")["reason"], "redirect")
                self.assertEqual(uskudar.answer(self.c, loc["hello"], lang)["reason"], "greet")


@unittest.skipIf(create_app is None, "requires Flask")
class EditionTests(unittest.TestCase):
    def test_new_profile_and_reopen(self):
        with tempfile.TemporaryDirectory() as d:
            for _ in range(2):
                app = create_app(db_path=Path(d) / "uskudar.db", uskudar_mode=True)
                a, b = app.test_client(), app.test_client()
                self.assertEqual(a.get("/map").status_code, 404)
                self.assertFalse(a.get("/api/config").json["demo_data"])
                state = a.post("/api/chat", json=dict(message="Staj", language="tr", private=True)).json["state"]
                question = dict(message="hangi belgeler gerekiyor?", language="tr", state=state, private=True)
                self.assertEqual(a.post("/api/chat", json=question).json["reply"]["intent"], "forms")
                self.assertFalse(b.post("/api/chat", json=question).json["reply"]["sources"])
                with app.app_context():
                    count = app.config["GET_DB"]().execute("SELECT COUNT(*) FROM evidence").fetchone()[0]
                    self.assertEqual(count, len(uskudar.ROWS) * 2)
