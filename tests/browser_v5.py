"""Run as python -m tests.browser_v5 with Chromium, Gunicorn and Playwright installed."""

import os
import secrets
import socket
import subprocess
import tempfile
import time
from pathlib import Path
from urllib.request import urlopen

from playwright.sync_api import sync_playwright

from demo import HOST, seed
from src import auth, db


def run():
    with tempfile.TemporaryDirectory() as folder, socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        address = "127.0.0.1:" + str(sock.getsockname()[1])
        sock.close()
        root = "http://" + address
        path = Path(folder) / "demo.db"
        conn = db.init_db(path)
        seed(conn)
        password = secrets.token_urlsafe(24)
        auth.create_admin(conn, "reviewer", password)
        conn.close()
        env = dict(
            os.environ,
            CAMPUS_BOT_SECRET=secrets.token_hex(32),
            CAMPUS_SOURCE_HOSTS=HOST,
            CAMPUS_BOT_DB=str(path),
            CAMPUS_BOT_BIND=address,
            WEB_CONCURRENCY="1",
            CAMPUS_BOT_RATE_LIMIT="300",
        )
        server = subprocess.Popen(["gunicorn", "-c", "gunicorn.conf.py", "wsgi:app"], env=env, stdout=subprocess.DEVNULL)
        try:
            for _ in range(70):
                try:
                    with urlopen(root + "/readyz", timeout=2) as res:
                        if res.status == 200:
                            break
                except OSError:
                    time.sleep(0.15)
            with sync_playwright() as pw:
                browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"), args=["--no-sandbox"])
                p = browser.new_page(viewport={"width": 1366, "height": 820}, locale="en-US", color_scheme="light")
                p.set_default_timeout(5000)
                errors = []
                p.on("pageerror", lambda err: errors.append(str(err)))
                p.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)

                def shot(name):
                    assert p.evaluate("document.documentElement.scrollWidth<=innerWidth"), name
                    p.screenshot(path=f"docs/v5/{name}.png")

                p.goto(root)
                p.wait_for_selector("#topics button")
                shot("light")
                p.click("#theme")
                p.reload()
                p.wait_for_selector("#topics button")
                assert p.locator("html").get_attribute("data-theme") == "dark"
                shot("dark")
                p.check("#save")
                p.click("#topics button:first-child")
                p.click("summary")
                shot("citation")
                p.click(".chips button:last-child")
                p.wait_for_selector("text=09:00")
                p.reload()
                p.wait_for_selector("text=09:00")
                p.uncheck("#save")
                p.reload()
                p.wait_for_selector("#topics button")
                assert p.locator("summary").count() == 0
                p.select_option("#lang", "tr")
                p.set_viewport_size({"width": 1024, "height": 720})
                shot("laptop")
                p.set_viewport_size({"width": 768, "height": 1024})
                shot("tablet")
                p.set_viewport_size({"width": 390, "height": 844})
                shot("mobile")
                p.click("#theme")
                p.select_option("#lang", "ar")
                assert p.locator("html").get_attribute("dir") == "rtl"
                shot("rtl")
                p.set_viewport_size({"width": 1366, "height": 900})
                p.goto(root + "/admin/login")
                p.fill("[name=username]", "reviewer")
                p.fill("[name=password]", password)
                p.press("[name=password]", "Enter")
                p.wait_for_selector(".tiles")
                shot("admin")
                p.goto(root + "/admin/documents")
                p.wait_for_selector("input[name=file]")
                shot("documents")
                p.fill("[name=title]", "Demo · Internship handbook")
                p.fill("[name=url]", "https://example.invalid/placement")
                p.select_option("[name=lang]", "en")
                p.select_option("[name=topic]", "internships")
                p.select_option("[name=facet]", "documents")
                p.fill("[name=expires]", "2099-01-01")
                p.set_input_files(
                    "[name=file]", dict(name="demo.txt", mimeType="text/plain", buffer=b"Demo: Internship documents include form D.")
                )
                p.click("[value=stage]")
                p.check("[name=index]")
                p.check("[name=review]")
                p.click("[value=publish]")
                p.wait_for_selector("text=live", state="attached")
                p.goto(root)
                p.select_option("#lang", "en")
                p.fill("#question", "What documents are required for an internship?")
                p.press("#question", "Enter")
                p.wait_for_selector("text=form D")
                assert not errors, errors
                print("Chromium", browser.version, "passed; console errors", errors)
                browser.close()
        finally:
            server.terminate()
            server.wait(timeout=15)


if __name__ == "__main__":
    run()
