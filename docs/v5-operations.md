# Operations

Use README.md for a local demo and initial administrator. For a Linux WSGI deployment, create an isolated Python 3.12 environment and install requirements-lock.txt. Keep the database outside the checkout. Use a persistent randomly generated signing key, shared by workers, and terminate TLS at a trusted proxy.

```sh
python -m pip install -r requirements-lock.txt
export CAMPUS_BOT_SECRET="$(python -c 'import secrets;print(secrets.token_hex(32))')"
export CAMPUS_BOT_DB="$PWD/instance/campusbot.db"
export CAMPUS_BOT_BIND=127.0.0.1:8000
gunicorn -c gunicorn.conf.py wsgi:app
```

The example generates an ephemeral key. For a service, provision that key once using the host secret manager. The CLI database selection is --db, separate from WSGI configuration. Use the same file when creating an administrator.

For Docker Compose, copy .env.example to .env, fill CAMPUS_BOT_SECRET, configure CAMPUS_SOURCE_HOSTS and run docker compose up --build -d. Run docker compose exec campusbot python main.py --db /data/campusbot.db --create-admin editor1 once. The named volume holds the database. Do not remove it during upgrades. Docker was unavailable for release testing.

## Configuration

- CAMPUS_SOURCE_HOSTS is a comma-separated list of exact hostnames with no scheme, port or wildcard. Source URLs require HTTPS with no credentials, query or fragment. Use example.invalid only in a disposable demo.
- CAMPUS_BOT_SECURE_COOKIES=1 requires HTTPS. CAMPUS_BOT_TRUST_PROXY=1 assumes exactly one trusted proxy sets forwarding headers. Leave both unset in local HTTP development.
- CAMPUS_BOT_RATE_LIMIT sets WSGI chat requests per address per minute per worker. WEB_CONCURRENCY defaults to 2, CAMPUS_BOT_THREADS to 4. Keep a small worker count with SQLite. Set proxy limits for the whole service.
- CAMPUS_BOT_STORE_UNANSWERED=1 allows redacted unresolved text for non-private requests. Default off. Local browser history is opt-in, limited to 30 threads and 50 turns per thread. Disabling storage clears the saved history for that origin. It leaves the visible session in memory until reload. Cookies and anonymous counters remain. The browser may use external services for speech recognition.
- CAMPUS_ADVISER is unset by default. With openai or ollama set CAMPUS_ADVISER_URL to the full chat endpoint, CAMPUS_ADVISER_MODEL and optionally CAMPUS_ADVISER_KEY. HTTPS is required except on loopback. Only a topic key and allowed next-question keys are sent. The provider can reorder location and hours when both have evidence. No raw chat or document is included. One attempt, 1.5 s socket timeout, 16 generated tokens and 12 calls per worker per minute. Keys outside the allowlist are ignored. Hosted services were not contacted. To use this option in Compose, explicitly pass the variables to the service via protected configuration.

## Upgrade and recovery

Stop writes and make an encrypted backup using the super administrator backup screen or SQLite's online backup API. Test the backup separately. Keep credentials, SQLite sidecars and backups outside Git. Start V5 on a copy of the previous file. Existing migrations run first, then evidence and passages are created idempotently. V4 intents remain training data. Confirm /readyz and sign in to review sources. Test an unsupported question and an approved one. Roll back with the previous application and the pre-upgrade backup. The JSON intent export omits evidence, audit and accounts. Use the database backup for full recovery.

If chat abstains, check language, host list, facet, approved selection, conflicting sources and expiry. A 422 upload can mean a malformed file, duplicate digest, unsupported format, oversized paragraph, missing topic or invalid metadata. The process must be able to write to the DB folder. For busy databases check storage latency and reduce workers first.
