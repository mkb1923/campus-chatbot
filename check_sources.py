"""Compare fixed public reference URLs. No fetched text is ever published or retained."""

import argparse
import hashlib
import http.client
import sqlite3
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

from src.db import connect, transaction
from src.uskudar import ROWS

URLS = {row["url"] for row in ROWS}


def digest(url):
    if url not in URLS:
        raise ValueError("Outside official catalog")
    link = urlsplit(url)
    if link.scheme != "https" or not (
        link.hostname in {"uskudar.edu.tr", "www.turkiye.gov.tr"} or link.hostname.endswith(".uskudar.edu.tr")
    ):
        raise ValueError("Invalid host")
    client = http.client.HTTPSConnection(link.hostname, timeout=5)
    try:
        client.request(
            "GET",
            link.path + ("?" + link.query if link.query else ""),
            headers={"User-Agent": "CampusSourceMonitor/7.0", "Accept-Encoding": "identity"},
        )
        response = client.getresponse()
        if response.status != 200 or response.headers.get_content_type() not in {"text/html", "application/pdf", "application/xhtml+xml"}:
            raise ValueError("Unexpected response")
        body = response.read(3000001)
        if not 100 < len(body) <= 3000000:
            raise ValueError("Invalid body size")
        return hashlib.sha256(body).hexdigest()
    finally:
        client.close()


def compare(conn, url, fetch=digest):
    if url not in URLS:
        raise ValueError
    key = "check:" + url
    old = conn.execute("SELECT value FROM uu_meta WHERE key=?", (key,)).fetchone()
    previous = old[0].split("|")[0] if old else ""
    try:
        current = fetch(url)
        status = "baseline" if not previous else ("changed" if current != previous else "same")
    except (ValueError, OSError, http.client.HTTPException):
        status = "unavailable"
        current = previous
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with transaction(conn):
        conn.execute("""CREATE TABLE IF NOT EXISTS uu_checks(
            id INTEGER PRIMARY KEY, url TEXT, checked TEXT, status TEXT, digest TEXT)""")
        conn.execute(
            "INSERT INTO uu_checks(url,checked,status,digest) VALUES (?,?,?,?)",
            (url, stamp, status, current if status != "unavailable" else None),
        )
        conn.execute("INSERT OR REPLACE INTO uu_meta VALUES (?,?)", (key, "|".join((previous or current, status, stamp, current))))
    return status


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--db", type=Path, default=Path("instance/uskudar.db"))
    p.add_argument("--limit", type=int, default=len(URLS))
    args = p.parse_args()
    if not args.db.is_file():
        p.error("Start V7 first")
    c = connect(args.db)
    try:
        if not c.execute("SELECT 1 FROM uu_meta WHERE key='seed6'").fetchone():
            p.error("Missing V7 metadata")
        failed = False
        for i, url in enumerate(sorted(URLS)[: max(0, args.limit)]):
            if i:
                time.sleep(1)
            status = compare(c, url)
            print(status, url)
            failed |= status == "unavailable"
        return int(failed)
    except sqlite3.Error:
        p.error("Check the V7 database")
    finally:
        c.close()


if __name__ == "__main__":
    raise SystemExit(main())
