"""Tests for main.py: command line options and the chat loop."""

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import main

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "intents.json"


def run(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err), \
            mock.patch("sys.stdin", io.StringIO("")), \
            mock.patch("builtins.input", side_effect=lambda prompt="": _next_line(stdin_lines)):
        code = main.main(argv)
    return code, out.getvalue(), err.getvalue()


stdin_lines = []


def _next_line(lines):
    if not lines:
        raise EOFError
    return lines.pop(0)


class CliTests(unittest.TestCase):
    def setUp(self):
        from unittest.mock import patch

        from demo import HOST, seed
        hosts=patch.dict("os.environ",CAMPUS_SOURCE_HOSTS=HOST)
        hosts.start()
        self.addCleanup(hosts.stop)
        self.dir = tempfile.TemporaryDirectory()
        from src.db import init_db
        self.db=str(Path(self.dir.name)/"cli.db")
        conn=init_db(self.db)
        seed(conn)
        conn.close()
        self.log = str(Path(self.dir.name) / "chat.jsonl")
        stdin_lines.clear()

    def tearDown(self):
        self.dir.cleanup()

    def chat(self, *lines, extra=()):
        stdin_lines[:] = list(lines)
        return run(["--log", self.log, "--db",self.db,*extra])

    def test_chat_answers_and_logs(self):
        code, out, _ = self.chat("kütüpane kaçta açılıyor", "peki hafta sonu", "exit")
        self.assertEqual(code, 0)
        self.assertIn("Kütüphane çalışma saatleri", out)  # V4: answers are structured
        self.assertIn("10:00–20:00", out)
        self.assertIn("Goodbye", out)
        self.assertEqual(len(Path(self.log).read_text(encoding="utf-8").splitlines()), 2)

    def test_no_log_option(self):
        self.chat("merhaba", "exit", extra=["--no-log"])
        self.assertFalse(Path(self.log).exists())

    def test_end_of_input_ends_the_chat(self):
        code, out, _ = self.chat("merhaba")
        self.assertEqual(code, 0)
        self.assertIn("Goodbye", out)

    def test_fallback_shows_suggestions(self):
        _, out, _ = self.chat("hava nasıl", "exit")
        self.assertIn("Try", out)

    def test_stats_from_log(self):
        self.chat("kütüphane kaçta açılıyor", "hava nasıl", "exit")
        _, out, _ = run(["--stats", "--log", self.log])
        self.assertIn("Messages:", out)
        self.assertIn("library_hours", out)

    def test_stats_with_broken_log(self):
        Path(self.log).write_bytes(b"{oops\n\xff\xfe\n[]\n")
        code, out, _ = run(["--stats", "--log", self.log])
        self.assertEqual(code, 0)
        self.assertIn("empty", out)

    def test_validate_ok_and_broken(self):
        code, out, _ = run(["--validate"])
        self.assertEqual(code, 0)
        self.assertIn("0 error(s)", out)
        broken = Path(self.dir.name) / "bad.json"
        broken.write_text("{not json", encoding="utf-8")
        code, _, err = run(["--validate", "--data", str(broken)])
        self.assertEqual(code, 1)
        self.assertIn("not valid JSON", err)

    def test_validate_reports_problems_with_exit_code(self):
        data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        data["intents"][5]["examples"] = {"tr": ["merhaba"], "en": []}      # example of another topic
        path = Path(self.dir.name) / "k.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        code, out, _ = run(["--validate", "--data", str(path)])
        self.assertEqual(code, 1)
        self.assertIn("ERROR", out)

    def test_clear_log_asks_first(self):
        self.chat("merhaba", "exit")
        stdin_lines[:] = ["n"]
        code, out, _ = run(["--clear-log", "--log", self.log])
        self.assertEqual(code, 1)
        self.assertTrue(Path(self.log).exists())
        stdin_lines[:] = ["y"]
        code, out, _ = run(["--clear-log", "--log", self.log])
        self.assertEqual(code, 0)
        self.assertFalse(Path(self.log).exists())

    def test_clear_log_yes_and_empty(self):
        self.chat("merhaba", "exit")
        self.assertEqual(run(["--clear-log", "--yes", "--log", self.log])[0], 0)
        self.assertFalse(Path(self.log).exists())
        code, out, _ = run(["--clear-log", "--yes", "--log", self.log])
        self.assertEqual(code, 0)
        self.assertIn("no conversation log", out)

    def test_missing_data_file_is_a_clean_error(self):
        code, _, err = run(["--data", str(Path(self.dir.name) / "nope.json"), "--no-log"])
        self.assertEqual(code, 1)
        self.assertIn("not found", err)
        self.assertNotIn("Traceback", err)


if __name__ == "__main__":
    unittest.main()
