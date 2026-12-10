"""V4 security regression tests (headers, look-up throttling, injection, upload handling, error pages)."""

import io
import re
import tempfile
import unittest
from pathlib import Path

try:
    from src import auth
    from src.webapp import create_app
except ImportError:                                  # Flask missing
    create_app = None

PASSWORD = "correct horse battery"


@unittest.skipIf(create_app is None, "Flask is not installed")
class SecurityV4(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.app = create_app(secret_key="s", rate_limit=1000, db_path=Path(self.dir.name) / "t.db")
        with self.app.app_context():
            auth.create_admin(self.app.config["GET_DB"](), "admin1", PASSWORD)
        self.client = self.app.test_client()

    def tearDown(self):
        self.dir.cleanup()

    def login(self):
        page = self.client.get("/admin/login")
        token = re.search(r'name="login_token" value="([^"]+)"', page.text).group(1)
        return self.client.post("/admin/login", data={"username": "admin1", "password": PASSWORD, "login_token": token})

    def csrf(self, path="/admin/"):
        return re.search(r'name="csrf_token" value="([^"]+)"', self.client.get(path).text).group(1)

    def test_security_headers_on_every_kind_of_page(self):
        for path in ("/", "/map", "/faq", "/support", "/admin/login", "/api/config", "/nope"):
            h = self.client.get(path).headers
            self.assertIn("script-src 'self'", h["Content-Security-Policy"], path)
            self.assertNotIn("unsafe-inline", h["Content-Security-Policy"], path)
            self.assertEqual(h["X-Content-Type-Options"], "nosniff", path)
            self.assertEqual(h["X-Frame-Options"], "DENY", path)
            self.assertEqual(h["Cross-Origin-Opener-Policy"], "same-origin", path)
            self.assertIn("microphone=(self)", h["Permissions-Policy"], path)
            self.assertIn("camera=()", h["Permissions-Policy"], path)

    def test_support_pages_are_not_cached(self):
        self.assertEqual(self.client.get("/support?code=T-0123456789").headers["Cache-Control"], "no-store")

    def test_ticket_code_lookups_are_throttled(self):
        codes = [self.client.get("/support?code=T-0123456789").status_code for _ in range(31)]
        self.assertEqual(codes[:30], [200] * 30)
        self.assertEqual(codes[30], 429)

    def test_ticket_lookup_does_not_reveal_other_tickets_or_accept_wildcards(self):
        for code in ("T-%", "T-__________", "' OR 1=1 --", "T-0123456789' OR '1'='1", "../../etc/passwd"):
            body = self.client.get("/support", query_string={"code": code, "lang": "en"}).text
            self.assertIn("No request was found", body, code)

    def test_sql_injection_strings_are_harmless_in_public_inputs(self):
        for path in ("/faq?q=%27%20OR%201%3D1%20--", "/faq?q=%25", "/faq?q=_"):
            self.assertEqual(self.client.get(path).status_code, 200, path)
        self.assertEqual(self.client.post("/api/chat", json={"message": "'; DROP TABLE intents; --"}).status_code, 200)
        self.assertEqual(self.client.post("/api/chat", json={"message": "kütüphane"}).status_code, 200)

    def test_ticket_text_is_escaped_for_the_admin(self):
        self.client.post("/support", data={"category": "other", "subject": "<script>alert(1)</script>", "message": "<img src=x onerror=alert(1)> test message", "lang": "en"})
        self.login()
        page = self.client.get("/admin/tickets").text
        self.assertNotIn("<script>alert(1)</script>", page)
        self.assertNotIn("<img src=x", page)
        self.assertIn("&lt;script&gt;", page)

    def test_restore_rejects_garbage_files_and_keeps_data(self):
        self.login()
        token = self.csrf("/admin/backup")
        for blob in (b"not a database", b"SQLite format 3\x00" + b"\x00" * 200, b""):
            res = self.client.post("/admin/backup/restore", data={"csrf_token": token, "confirm": "RESTORE",
                                                                  "file": (io.BytesIO(blob), "x.db")}, content_type="multipart/form-data")
            self.assertIn(res.status_code, (200, 302, 400, 422))
            self.assertEqual(self.client.get("/admin/intents").status_code, 200)
        self.assertEqual(self.client.post("/api/chat", json={"message": "kütüphane saatleri"}).status_code, 200)

    def test_errors_do_not_leak_internals(self):
        for res in (self.client.get("/api/nothing"), self.client.post("/api/chat", data="x", content_type="text/plain"),
                    self.client.post("/api/chat", json={"message": 5})):
            text = res.get_data(as_text=True)
            for leak in ("Traceback", "sqlite3", "/home/", "werkzeug"):
                self.assertNotIn(leak, text)

    def test_session_cookie_flags(self):
        res = self.login()
        cookies = " ".join(res.headers.getlist("Set-Cookie"))
        self.assertIn("HttpOnly", cookies)
        self.assertIn("SameSite=Strict", cookies)

    def test_static_path_traversal_is_blocked(self):
        for path in ("/static/../src/auth.py", "/static/%2e%2e/src/auth.py", "/static/..%2fdata/intents.json"):
            self.assertNotEqual(self.client.get(path).status_code, 200, path)

    def test_hsts_only_when_secure_cookies_are_on(self):
        self.assertNotIn("Strict-Transport-Security", self.client.get("/").headers)


if __name__ == "__main__":
    unittest.main()


@unittest.skipIf(create_app is None, "Flask is not installed")
class BackupPermissions(unittest.TestCase):
    def test_restore_safety_copy_is_private(self):
        import os
        import stat

        from src import backup, db
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "t.db"
            conn = db.init_db(path)
            auth.create_admin(conn, "boss", PASSWORD)
            conn.commit()
            good = Path(tmp) / "good.db"
            good.write_bytes(backup.make_backup(conn))
            safety = backup.restore(conn, str(path), str(good))
            conn.close()
            self.assertEqual(stat.S_IMODE(os.stat(safety).st_mode), 0o600)
            self.assertEqual(stat.S_IMODE(os.stat(Path(safety).parent).st_mode), 0o700)
