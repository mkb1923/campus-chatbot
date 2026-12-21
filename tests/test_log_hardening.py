"""Tests for log redaction, rotation, clearing and robust reading."""

import json
import os
import tempfile
import threading
import unittest
from pathlib import Path

from src.conversation_log import ConversationLogger, clean_text, clear_log, log_files, log_statistics, read_log, redact


class RedactTests(unittest.TestCase):
    def test_personal_data_is_hidden(self):
        cases = {
            "tel +90 532 123 45 67": "tel [number]",
            "iban TR33 0006 1005 1978 6457 8413 26": "iban [iban]",
            "kart 4111 1111 1111 1111": "kart [number]",
            "oda 10045": "oda [number]",
            "bak https://example.com/x?id=1 burası": "bak [link] burası",
            "benim adım Ali Veli ve": "benim adım [name] ve",
            "my name is Jane Doe": "my name is [name]",
            "şifrem: abc123": "şifrem [secret]",
            "password is hunter2": "password [secret]",
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(redact(text), expected)

    def test_harmless_text_is_kept(self):
        for text in ["saat 14:30", "B Blok 2. kat", "300 TL", "2026 güz dönemi", "room 12",
                     "kütüphane kaçta açılıyor?"]:
            with self.subTest(text=text):
                self.assertEqual(redact(text), text)

    def test_clean_text_removes_control_characters_and_cuts(self):
        self.assertEqual(clean_text("a\x00b\x1bc\nd", 100), "a b c\nd")
        self.assertEqual(len(clean_text("x" * 1000, 50)), 50)


class LoggerTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = Path(self.dir.name) / "logs" / "chat.jsonl"

    def tearDown(self):
        self.dir.cleanup()

    def test_long_messages_are_cut_before_writing(self):
        ConversationLogger(self.path, "s1").log("x" * 5000, "y" * 9000, None, 0, "tr")
        entry = read_log(self.path)[0]
        self.assertEqual(len(entry["user"]), 500)
        self.assertEqual(len(entry["bot"]), 2000)

    def test_user_text_is_redacted_in_file(self):
        ConversationLogger(self.path, "s1").log("mail a@b.com no 2300012345", "ok", "x", 1, "tr")
        raw = self.path.read_text(encoding="utf-8")
        self.assertNotIn("a@b.com", raw)
        self.assertNotIn("2300012345", raw)

    @unittest.skipIf(os.name == "nt", "file modes are not supported on Windows")
    def test_file_is_private(self):
        ConversationLogger(self.path, "s1").log("hi", "hello", None, 0, "en")
        self.assertEqual(self.path.stat().st_mode & 0o077, 0)

    def test_log_rotates_and_keeps_limited_backups(self):
        logger = ConversationLogger(self.path, "s1", max_bytes=300, backups=2)
        for number in range(40):
            logger.log("message %d" % number, "answer", "tag", 1, "en")
        files = log_files(self.path)
        self.assertLessEqual(len(files), 3)                     # current + 2 backups
        self.assertTrue(all(f.stat().st_size < 1000 for f in files))
        newest = read_log(self.path, include_backups=True)[-1]
        self.assertEqual(newest["user"], "message 39")          # order is preserved

    def test_parallel_writes_with_rotation_lose_nothing_or_break_lines(self):
        def work(name):
            logger = ConversationLogger(self.path, name, max_bytes=2000, backups=50)
            for number in range(25):
                logger.log("m%d" % number, "answer", "tag", 1, "en")
        threads = [threading.Thread(target=work, args=("s%d" % n,)) for n in range(6)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        raw_lines = sum(len(f.read_text(encoding="utf-8").splitlines()) for f in log_files(self.path))
        self.assertEqual(raw_lines, 150)
        self.assertEqual(len(read_log(self.path, include_backups=True)), 150)   # every line is valid JSON

    def test_rotation_without_backups_just_resets(self):
        logger = ConversationLogger(self.path, "s1", max_bytes=100, backups=0)
        for number in range(10):
            logger.log("m%d" % number, "a", None, 0, "en")
        self.assertEqual(len(log_files(self.path)), 1)

    def test_clear_log_removes_all_files(self):
        logger = ConversationLogger(self.path, "s1", max_bytes=200, backups=2)
        for number in range(20):
            logger.log("m%d" % number, "a", None, 0, "en")
        self.assertGreater(len(log_files(self.path)), 1)
        removed = clear_log(self.path)
        self.assertGreater(removed, 1)
        self.assertEqual(log_files(self.path), [])
        self.assertEqual(clear_log(self.path), 0)               # nothing left: no error

    def test_clear_log_does_not_touch_other_files(self):
        other = self.path.parent / "keep.txt"
        ConversationLogger(self.path, "s1").log("a", "b", None, 0, "en")
        other.write_text("keep")
        clear_log(self.path)
        self.assertTrue(other.exists())

    def test_logging_errors_do_not_crash_the_chat(self):
        logger = ConversationLogger(self.path, "s1")
        self.path.mkdir()                           # a directory where the file should be
        logger.log("a", "b", None, 0, "en")                     # must not raise
        self.assertTrue(logger.failed)


class ReadAndStatsTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = Path(self.dir.name) / "log.jsonl"

    def tearDown(self):
        self.dir.cleanup()

    def test_malformed_log_is_read_without_errors(self):
        good = json.dumps({"user": "kütüphane", "intent": "library_hours", "session": "a", "language": "tr"})
        lines = [
            good, "{broken json", "[1, 2, 3]", "null", '"text"', "", "42",
            "x" * 30000, '{"user": 5, "intent": ["x"], "session": null}', good,
        ]
        self.path.write_bytes(("\n".join(lines) + "\n").encode("utf-8") + b"\xff\xfe bad bytes\n")
        entries = read_log(self.path)
        self.assertEqual(len([e for e in entries if e.get("intent") == "library_hours"]), 2)
        stats = log_statistics(entries)                         # must not raise either
        self.assertEqual(stats["top_intents"][0], ("library_hours", 2))

    def test_missing_log_is_empty(self):
        self.assertEqual(read_log(self.path), [])
        self.assertEqual(log_statistics([])["fallback_rate"], 0.0)

    def test_stats_never_show_private_data(self):
        # An old log line written before redaction existed:
        old = {"user": "numaram 2300012345 mail ali@x.edu şifrem: gizli123", "intent": "fallback", "session": "a"}
        self.path.write_text(json.dumps(old) + "\n", encoding="utf-8")
        shown = str(log_statistics(read_log(self.path))["top_unanswered"])
        for secret in ("2300012345", "ali@x.edu", "gizli123"):
            self.assertNotIn(secret, shown)

    def test_clarification_questions_are_not_listed_as_topics(self):
        rows = [{"user": "a", "intent": "clarify", "session": "s"}, {"user": "b", "intent": "wifi", "session": "s"}]
        self.assertEqual(log_statistics(rows)["top_intents"], [("wifi", 1)])

    def test_stats_cut_long_texts(self):
        entry = {"user": "çok " * 100, "intent": "fallback", "session": "a"}
        self.path.write_text(json.dumps(entry) + "\n", encoding="utf-8")
        text, _ = log_statistics(read_log(self.path))["top_unanswered"][0]
        self.assertLessEqual(len(text), 60)


if __name__ == "__main__":
    unittest.main()
