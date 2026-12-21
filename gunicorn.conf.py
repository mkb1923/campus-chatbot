"""gunicorn settings. Everything can be changed with environment variables."""

import os

bind = os.environ.get("CAMPUS_BOT_BIND", "0.0.0.0:8000")
workers = int(os.environ.get("WEB_CONCURRENCY", "2"))      # SQLite (WAL) copes with a few workers; see docs/deployment.md
threads = int(os.environ.get("CAMPUS_BOT_THREADS", "4"))
timeout = 30
graceful_timeout = 20
keepalive = 5
max_requests = 2000                 # recycle workers now and then
max_requests_jitter = 200
accesslog = "-"
errorlog = "-"
limit_request_line = 4094
limit_request_field_size = 8190
control_socket_disable = True
