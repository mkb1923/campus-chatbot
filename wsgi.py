"""Production entry point (for gunicorn, waitress or any WSGI server).

    gunicorn -c gunicorn.conf.py wsgi:app

Settings come from environment variables (see docs/deployment.md):
    CAMPUS_BOT_SECRET   required: signing key shared by every worker (a random key per process would break the sessions)
    CAMPUS_BOT_DB       SQLite file (default: instance/uskudar.db)
    CAMPUS_BOT_RATE_LIMIT  chat requests per client and minute (default: built-in limit)
"""

import os
from pathlib import Path

from src.webapp import create_app

_secret = os.environ.get("CAMPUS_BOT_SECRET", "")
if len(_secret) < 32:
    raise RuntimeError(
        "Set CAMPUS_BOT_SECRET to a random string of at least 32 characters, e.g. python -c 'import secrets; print(secrets.token_hex(32))'"
    )

_db = Path(os.environ.get("CAMPUS_BOT_DB", Path(__file__).resolve().parent / "instance" / "uskudar.db"))
_db.parent.mkdir(parents=True, exist_ok=True)
_limit = {"rate_limit": int(os.environ["CAMPUS_BOT_RATE_LIMIT"])} if os.environ.get("CAMPUS_BOT_RATE_LIMIT") else {}
app = create_app(uskudar_mode=_db.name == "uskudar.db", db_path=_db, secret_key=_secret, **_limit)
