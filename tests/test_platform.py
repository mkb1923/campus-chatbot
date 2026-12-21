"""Tests for the SQLite layer, knowledge store, admin accounts, analytics and the V2 engine (no Flask needed)."""

import json
import sqlite3
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path

from src import analytics, auth, db, kbstore
from src.bot import Chatbot

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "intents.json"
SEED_COUNT = len(json.loads(DATA.read_text(encoding="utf-8"))["intents"])  # relative: the shipped KB grows
PASSWORD = "correct horse battery"


def mem(test):
    """An in-memory database that is closed when the test ends."""
    conn = db.init_db(":memory:")
    test.addCleanup(conn.close)
    return conn


def fresh_db():
    conn = db.init_db(":memory:")
    kbstore.seed_from_json(conn, DATA)
    return conn


def new_intent(tag="bikes", pattern="bisiklet\\w*", example="bisiklet nerede"):
    return {"tag": tag, "title": {"tr": "Bisiklet", "en": "Bikes"}, "patterns": [pattern], "keywords": [],
            "responses": {"tr": ["Demo bisiklet parkı A kapısında."], "en": ["Demo bike racks at Gate A."]},
            "examples": {"tr": [example], "en": []}, "followups": [], "enabled": True}


class DatabaseTests(unittest.TestCase):
    def test_schema_version_and_foreign_keys(self):
        conn = mem(self)
        self.assertEqual(db.schema_version(conn), db.SCHEMA_VERSION)
        self.assertEqual(conn.execute("PRAGMA foreign_keys").fetchone()[0], 1)
        self.assertEqual(db.migrate(conn), 0)          # running again applies nothing
        self.assertEqual(db.schema_version(conn), db.SCHEMA_VERSION)

    def test_newer_schema_is_refused(self):
        conn = mem(self)
        conn.execute("PRAGMA user_version = 99")
        with self.assertRaises(Exception):
            db.migrate(conn)

    def test_persistence_on_disk(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "sub" / "x.db"
            conn = db.init_db(path)
            kbstore.seed_from_json(conn, DATA)
            conn.close()
            again = db.connect(path)
            self.assertEqual(len(kbstore.export_data(again)["intents"]), SEED_COUNT)
            again.close()

    def test_transaction_rolls_back(self):
        conn = mem(self)
        with self.assertRaises(RuntimeError), db.transaction(conn):
            db.set_meta(conn, "x", "1")
            raise RuntimeError("boom")
        self.assertEqual(db.get_meta(conn, "x", "none"), "none")

    def test_foreign_key_enforced(self):
        conn = mem(self)
        with self.assertRaises(sqlite3.IntegrityError):
            conn.execute("INSERT INTO intent_patterns(intent_id, pattern) VALUES (999, 'x')")


class KnowledgeStoreTests(unittest.TestCase):
    def setUp(self):
        self.conn = fresh_db()
        self.addCleanup(self.conn.close)

    def test_seed_matches_json_and_is_clean(self):
        errors, warnings, kb = kbstore.check_db(self.conn)
        self.assertEqual((errors, warnings), ([], []))
        self.assertEqual(len(kb.intents), SEED_COUNT)
        self.assertEqual(len(kb.categories), 7)

    def test_export_round_trip(self):
        original = json.loads(DATA.read_text(encoding="utf-8"))
        exported = kbstore.export_data(self.conn)
        self.assertEqual([i["tag"] for i in exported["intents"]], [i["tag"] for i in original["intents"]])
        other = mem(self)
        kbstore.import_data(other, exported)
        self.assertEqual(kbstore.export_data(other)["intents"], exported["intents"])

    def test_create_update_delete_changes_answers(self):
        new_id, _ = kbstore.publish(self.conn, lambda c: kbstore.save_intent(c, None, new_intent()))
        bot = Chatbot(kbstore.load_knowledge_db(self.conn))
        self.assertIn("A kapısında", bot.respond("bisiklet nerede").text)
        changed = new_intent()
        changed["responses"]["tr"] = ["Yeni demo cevap."]
        kbstore.publish(self.conn, lambda c: kbstore.save_intent(c, new_id, changed))
        self.assertIn("Yeni demo cevap", Chatbot(kbstore.load_knowledge_db(self.conn)).respond("bisiklet nerede").text)
        kbstore.publish(self.conn, lambda c: kbstore.delete_intent(c, new_id))
        self.assertNotIn("Yeni demo", Chatbot(kbstore.load_knowledge_db(self.conn)).respond("bisiklet nerede").text)

    def test_invalid_change_is_rolled_back(self):
        before = kbstore.export_data(self.conn)
        before_version = kbstore.kb_version(self.conn)
        bad = new_intent(pattern="(a+)+$")             # catastrophic regex
        with self.assertRaises(kbstore.KnowledgeError):
            kbstore.publish(self.conn, lambda c: kbstore.save_intent(c, None, bad))
        self.assertEqual(kbstore.export_data(self.conn), before)
        self.assertEqual(kbstore.kb_version(self.conn), before_version)

    def test_unreachable_example_is_rejected(self):
        bad = new_intent(example="tamamen alakasız bir cümle")
        with self.assertRaises(kbstore.KnowledgeError) as ctx:
            kbstore.publish(self.conn, lambda c: kbstore.save_intent(c, None, bad))
        self.assertTrue(any("unreachable" in p for p in ctx.exception.problems))

    def test_duplicate_tag_rejected(self):
        with self.assertRaises(kbstore.KnowledgeError):
            kbstore.publish(self.conn, lambda c: kbstore.save_intent(c, None, new_intent(tag="library_hours")))

    def test_preview_never_persists(self):
        errors, _warnings, kb = kbstore.preview(self.conn, lambda c: kbstore.save_intent(c, None, new_intent()))
        self.assertEqual(errors, [])
        self.assertIn("bikes", [i.tag for i in kb.intents])
        self.assertNotIn("bikes", [i["tag"] for i in kbstore.export_data(self.conn)["intents"]])

    def test_disabled_intent_is_ignored_by_bot(self):
        data = kbstore.export_data(self.conn)
        data["intents"][0]["enabled"] = False
        other = mem(self)
        kbstore.import_data(other, data)
        tags = [i.tag for i in kbstore.load_knowledge_db(other).intents]
        self.assertNotIn(data["intents"][0]["tag"], tags)

    def test_sql_injection_text_is_stored_literally(self):
        evil = new_intent(tag="evil")
        evil["title"]["en"] = "x'); DROP TABLE intents;--"
        kbstore.publish(self.conn, lambda c: kbstore.save_intent(c, None, evil))
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM intents").fetchone()[0], SEED_COUNT + 1)
        titles = [i["title"]["en"] for i in kbstore.export_data(self.conn)["intents"]]
        self.assertIn("x'); DROP TABLE intents;--", titles)

    def test_bad_import_leaves_kb_untouched(self):
        before = kbstore.export_data(self.conn)
        for bad in ({"intents": "nope"}, [], {"intents": [{"tag": "x"}]}, None):
            with self.assertRaises(Exception):
                kbstore.import_data(self.conn, bad)
        self.assertEqual(kbstore.export_data(self.conn), before)

    def test_category_delete_keeps_intents(self):
        cid = self.conn.execute("SELECT id FROM categories WHERE slug = 'library'").fetchone()[0]
        kbstore.publish(self.conn, lambda c: kbstore.delete_category(c, cid))
        self.assertEqual(len(kbstore.export_data(self.conn)["intents"]), SEED_COUNT)


class AuthTests(unittest.TestCase):
    def setUp(self):
        self.conn = mem(self)
        self.admin_id = auth.create_admin(self.conn, "admin1", PASSWORD)
        self.real_now = auth.now

    def tearDown(self):
        auth.now = self.real_now

    def test_scrypt_hash_and_verify(self):
        stored = auth.hash_password(PASSWORD)
        self.assertTrue(stored.startswith("scrypt$"))
        self.assertNotIn(PASSWORD, stored)
        self.assertTrue(auth.verify_password(stored, PASSWORD))
        self.assertFalse(auth.verify_password(stored, PASSWORD + "x"))
        self.assertNotEqual(stored, auth.hash_password(PASSWORD))      # random salt
        self.assertFalse(auth.verify_password("garbage", PASSWORD))

    def test_weak_passwords_and_names_rejected(self):
        for name, pw in (("admin2", "short"), ("admin2", "admin2admin2admin2"), ("a", PASSWORD), ("bad name!", PASSWORD)):
            with self.assertRaises(auth.AuthError):
                auth.create_admin(self.conn, name, pw)

    def test_no_default_account(self):
        self.assertEqual(mem(self).execute("SELECT COUNT(*) FROM admin_users").fetchone()[0], 0)

    def test_authenticate(self):
        self.assertIsNotNone(auth.authenticate(self.conn, "admin1", PASSWORD))
        self.assertIsNone(auth.authenticate(self.conn, "admin1", "wrong password!!"))
        self.assertIsNone(auth.authenticate(self.conn, "nobody", PASSWORD))

    def test_lockout_after_failures(self):
        for _ in range(5):
            self.assertIsNone(auth.authenticate(self.conn, "admin1", "wrong password!!"))
        self.assertIsNone(auth.authenticate(self.conn, "admin1", PASSWORD))        # locked, even with right password
        start = self.real_now()
        auth.now = lambda: start + timedelta(minutes=16)
        self.assertIsNotNone(auth.authenticate(self.conn, "admin1", PASSWORD))

    def test_session_lifecycle_and_expiry(self):
        token, csrf = auth.create_session(self.conn, self.admin_id)
        self.assertEqual(auth.get_session(self.conn, token)["csrf"], csrf)
        stored = self.conn.execute("SELECT * FROM admin_sessions").fetchone()
        self.assertNotIn(token, " ".join(str(v) for v in tuple(stored)))     # only a hash is stored
        start = self.real_now()
        auth.now = lambda: start + timedelta(minutes=31)
        self.assertIsNone(auth.get_session(self.conn, token))                # idle timeout
        auth.now = self.real_now
        token2, _ = auth.create_session(self.conn, self.admin_id)
        auth.delete_session(self.conn, token2)
        self.assertIsNone(auth.get_session(self.conn, token2))
        self.assertIsNone(auth.get_session(self.conn, None))
        self.assertIsNone(auth.get_session(self.conn, "forged"))

    def test_password_change_signs_out_other_sessions(self):
        keep, _ = auth.create_session(self.conn, self.admin_id)
        other, _ = auth.create_session(self.conn, self.admin_id)
        key = auth.get_session(self.conn, keep)["key"]
        auth.set_password(self.conn, self.admin_id, "another long passphrase", keep_session=key)
        self.assertIsNotNone(auth.get_session(self.conn, keep))
        self.assertIsNone(auth.get_session(self.conn, other))

    def test_csrf_comparison(self):
        self.assertTrue(auth.csrf_ok("abc", "abc"))
        for bad in (None, "", "abd"):
            self.assertFalse(auth.csrf_ok("abc", bad))


class AnalyticsTests(unittest.TestCase):
    def setUp(self):
        self.conn = fresh_db()
        self.addCleanup(self.conn.close)

    def add(self, kind="answer", tag="library", lang="tr", conf="high", score=0.9, ms=2.0, text=None):
        return analytics.record_event(self.conn, lang=lang, kind=kind, intent_tag=tag if kind != "fallback" else None,
                                      category="library", context_category=None, confidence=conf, confidence_score=score,
                                      response_ms=ms, corrected=False, text_if_unanswered=text)

    def summary(self, **kw):
        start, end = analytics.parse_range(None, None)
        return analytics.summary(self.conn, start, end, **kw)

    def test_empty_state(self):
        data = self.summary()
        self.assertEqual((data["total"], data["match_rate"], data["fallback_rate"]), (0, 0.0, 0.0))
        self.assertIsNone(data["avg_response_ms"])
        self.assertIsNone(data["feedback"]["satisfaction"])

    def test_numbers_are_exact(self):
        for _ in range(3):
            self.add(ms=2.0)
        self.add(kind="fallback", conf="low", ms=4.0, lang="en")
        self.add(tag="dining", lang="en", conf="low", score=0.4, ms=6.0)
        data = self.summary()
        self.assertEqual(data["total"], 5)
        self.assertEqual(data["answered"], 4)
        self.assertAlmostEqual(data["match_rate"], 0.8)
        self.assertAlmostEqual(data["fallback_rate"], 0.2)
        self.assertAlmostEqual(data["avg_response_ms"], 3.2)
        self.assertEqual(data["topics"][0], {"tag": "library", "count": 3})
        self.assertEqual({r["lang"]: r["count"] for r in data["languages"]}, {"tr": 3, "en": 2})
        self.assertEqual(data["low_confidence"][0]["tag"], "dining")
        self.assertEqual(data["daily"][-1]["count"], 5)

    def test_feedback_replaces_previous_vote(self):
        event = self.add()
        self.assertTrue(analytics.set_feedback(self.conn, event, 1))
        self.assertTrue(analytics.set_feedback(self.conn, event, -1))
        data = self.summary()
        self.assertEqual((data["feedback"]["up"], data["feedback"]["down"]), (0, 1))
        self.assertFalse(analytics.set_feedback(self.conn, 9999, 1))
        self.assertFalse(analytics.set_feedback(self.conn, event, 5))

    def test_no_text_stored_by_default(self):
        self.add(kind="fallback")
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM unanswered_texts").fetchone()[0], 0)
        # the function stores text only when it is given; the web layer passes it only when the operator opted in
        columns = [r[1] for r in self.conn.execute("PRAGMA table_info(chat_events)")]
        self.assertFalse({"text", "message", "ip", "session"} & set(columns))

    def test_unanswered_text_is_redacted(self):
        self.add(kind="fallback", text="mail me at someone@example.com or 05321234567")
        stored = self.conn.execute("SELECT text FROM unanswered_texts").fetchone()[0]
        self.assertNotIn("someone@example.com", stored)
        self.assertNotIn("05321234567", stored)

    def test_csv_export_and_formula_injection(self):
        self.add()
        start, end = analytics.parse_range(None, None)
        data = analytics.summary(self.conn, start, end)
        data["topics"][0]["tag"] = "=HYPERLINK(\"http://x\")"
        text = analytics.to_csv(data, "topics")
        self.assertTrue(text.startswith("topic,questions"))
        self.assertNotIn("\n=HYPERLINK", text)
        with self.assertRaises(ValueError):
            analytics.to_csv(data, "nope")

    def test_range_parsing(self):
        with self.assertRaises(ValueError):
            analytics.parse_range("2025-13-01", None)
        with self.assertRaises(ValueError):
            analytics.parse_range("2025-05-02", "2025-05-01")
        with self.assertRaises(ValueError):
            analytics.parse_range("'; DROP TABLE chat_events;--", None)

    def test_clear_all(self):
        self.add()
        self.assertEqual(analytics.clear_all(self.conn), 1)
        self.assertEqual(self.summary()["total"], 0)


class EngineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from src.knowledge import load_knowledge
        cls.kb = load_knowledge(DATA)

    def ask(self, text):
        return Chatbot(self.kb).respond(text)

    def test_turkish_suffix_forms(self):
        for text in ("kütüphanedeki çalışma saatleri", "yemekhanenin menüsü nedir", "kütüphane kaçta açılıyor"):
            self.assertNotEqual(self.ask(text).kind, "fallback", text)

    def test_llm_question_gets_honest_answer(self):
        self.assertIn("LLM", self.ask("sen chatgpt misin").text)
        self.assertIn("LLM", self.ask("are you an AI language model").text)

    def test_small_talk(self):
        self.assertEqual(self.ask("teşekkürler").intent, "thanks")
        self.assertEqual(self.ask("nasılsın").intent, "how_are_you")

    def test_multi_intent(self):
        reply = self.ask("kütüphane saatleri ve yemekhane saatleri")
        self.assertEqual(reply.kind, "multi")
        self.assertGreaterEqual(len(reply.intents), 2)

    def test_gibberish_is_fallback_not_confident(self):
        reply = self.ask("qwxz plmk vbnt")
        self.assertEqual(reply.kind, "fallback")

    def test_noisy_message_is_not_high_confidence(self):
        reply = self.ask("bugün hava çok güzel ama ben kütüphane hakkında bir şey düşünüyordum belki sonra bakarım")
        self.assertNotEqual(reply.confidence, "high")

    def test_confidence_fields(self):
        reply = self.ask("kütüphane kaçta açılıyor")
        self.assertEqual(reply.confidence, "high")
        self.assertTrue(0.8 <= reply.confidence_score <= 1.0)

    def test_context_suggestions_follow_topic(self):
        reply = self.ask("kütüphane kaçta açılıyor")
        self.assertTrue(reply.suggestions)

    def test_demo_data_flag_and_labels(self):
        self.assertTrue(self.kb.demo_data)
        self.assertGreaterEqual(len(self.kb.categories), 5)

    def test_every_intent_has_both_languages_and_examples(self):
        for intent in self.kb.intents:
            self.assertTrue(intent.responses["tr"] and intent.responses["en"], intent.tag)
        total = sum(len(i.examples.get("tr", [])) + len(i.examples.get("en", [])) for i in self.kb.intents)
        self.assertGreater(total, 60)


if __name__ == "__main__":
    unittest.main()


class CliTests(unittest.TestCase):
    def test_disabled_intent_in_json_is_skipped(self):
        from src.knowledge import build_knowledge
        data = json.loads(DATA.read_text(encoding="utf-8"))
        data["intents"][-1]["enabled"] = False
        tags = [i.tag for i in build_knowledge(data).intents]
        self.assertNotIn(data["intents"][-1]["tag"], tags)
        self.assertEqual(len(tags), len(data["intents"]) - 1)

    def test_create_admin_and_kb_export_import(self):
        from unittest import mock

        import main
        with tempfile.TemporaryDirectory() as folder:
            db_path = str(Path(folder) / "i" / "c.db")
            with mock.patch("getpass.getpass", side_effect=[PASSWORD, PASSWORD]):
                self.assertEqual(main.main(["--create-admin", "boss", "--db", db_path]), 0)
            conn = db.connect(db_path)
            row = auth.authenticate(conn, "boss", PASSWORD)
            self.assertIsNotNone(row)
            conn.close()
            with mock.patch("getpass.getpass", side_effect=[PASSWORD, "different long password"]):
                self.assertEqual(main.main(["--create-admin", "boss2", "--db", db_path]), 1)
            with mock.patch("getpass.getpass", side_effect=["short", "short"]):
                self.assertEqual(main.main(["--create-admin", "boss3", "--db", db_path]), 1)
            out = str(Path(folder) / "kb.json")
            self.assertEqual(main.main(["--export-kb", out, "--db", db_path]), 0)
            self.assertEqual(len(json.loads(Path(out).read_text(encoding="utf-8"))["intents"]), SEED_COUNT)
            self.assertEqual(main.main(["--import-kb", out, "--db", db_path]), 0)
            Path(out).write_text("{broken", encoding="utf-8")
            self.assertEqual(main.main(["--import-kb", out, "--db", db_path]), 1)


class ConcurrencyTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.path = Path(self.dir.name) / "c.db"
        with db.open_db(self.path) as conn:
            kbstore.seed_from_json(conn, DATA)
            auth.create_admin(conn, "admin1", PASSWORD)

    def run_threads(self, work, count=8):
        import threading
        errors = []

        def target(n):
            conn = db.connect(self.path)
            try:
                work(conn, n)
            except Exception as error:               # noqa: BLE001 - collected and asserted below
                errors.append(repr(error))
            finally:
                conn.close()
        threads = [threading.Thread(target=target, args=(n,)) for n in range(count)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(60)
        return errors

    def test_parallel_event_writes_are_all_stored(self):
        def work(conn, n):
            for _ in range(25):
                analytics.record_event(conn, lang="tr", kind="answer", intent_tag="library_hours", category=None,
                                       context_category=None, confidence="high", confidence_score=0.9,
                                       response_ms=1.0, corrected=False)
        self.assertEqual(self.run_threads(work), [])
        with db.open_db(self.path) as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM chat_events").fetchone()[0], 200)

    def test_parallel_publishes_stay_consistent(self):
        def work(conn, n):
            kbstore.publish(conn, lambda c: kbstore.save_intent(c, None, new_intent(
                tag="t%d" % n, pattern="zzwordx%d\\w*" % n, example="zzwordx%d var mi" % n)))
        self.assertEqual(self.run_threads(work), [])
        with db.open_db(self.path) as conn:
            errors, _warnings, kb = kbstore.check_db(conn)
            self.assertEqual(errors, [])
            self.assertEqual(len(kb.intents), SEED_COUNT + 8)

    def test_failed_logins_are_counted_atomically(self):
        def work(conn, n):
            auth.authenticate(conn, "admin1", "wrong password!!")
        self.assertEqual(self.run_threads(work, count=4), [])
        with db.open_db(self.path) as conn:
            row = conn.execute("SELECT failed_attempts, locked_until FROM admin_users").fetchone()
            self.assertEqual(row["failed_attempts"], 4)
            self.assertIsNone(auth.authenticate(conn, "admin1", "wrong password!!"))
            self.assertIsNone(auth.authenticate(conn, "admin1", PASSWORD))      # now locked

    def test_duplicate_admin_in_parallel(self):
        def work(conn, n):
            auth.create_admin(conn, "samename", PASSWORD)
        errors = self.run_threads(work, count=4)
        self.assertEqual(len(errors), 3)
        with db.open_db(self.path) as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM admin_users WHERE username='samename'").fetchone()[0], 1)

    def test_nested_transaction_rolls_back_only_inner(self):
        with db.open_db(self.path) as conn:
            with db.transaction(conn):
                db.set_meta(conn, "outer", "1")
                with self.assertRaises(RuntimeError), db.transaction(conn):
                    db.set_meta(conn, "inner", "1")
                    raise RuntimeError("x")
            self.assertEqual(db.get_meta(conn, "outer", "-"), "1")
            self.assertEqual(db.get_meta(conn, "inner", "-"), "-")


class SynonymPersistenceTests(unittest.TestCase):
    """V3: synonym groups of the knowledge file survive the SQLite round trip."""

    def test_synonyms_round_trip(self):
        conn = mem(self)
        kbstore.seed_from_json(conn, DATA)
        groups = kbstore.export_data(conn)["synonyms"]
        self.assertGreater(len(groups), 10)
        errors, _w, kb = kbstore.check_db(conn)
        self.assertEqual(errors, [])
        self.assertEqual(len(kb.synonyms), len(groups))
        again = kbstore.export_data(conn)
        kbstore.import_data(conn, again)
        self.assertEqual(kbstore.export_data(conn)["synonyms"], groups)
