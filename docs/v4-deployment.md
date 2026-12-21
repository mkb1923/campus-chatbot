# Deployment guide

KampüsBot has three ways to run. Only the second and third are meant for anything beyond your own laptop.

| Mode | Command | Use for |
|---|---|---|
| Terminal chat | `python main.py` | the bot alone, no Flask needed |
| Flask development server | `python main.py --web` | local development and demos **only**. It prints a warning and is not hardened for production |
| WSGI server (gunicorn) | `gunicorn -c gunicorn.conf.py wsgi:app` | the supported way to serve the web app |

## Configuration (environment variables)

| Variable | Default | Meaning |
|---|---|---|
| `CAMPUS_BOT_SECRET` | none, **required by `wsgi.py`** (32+ characters) | Signs conversation state, feedback tokens and sessions. All workers must share it; a random key per process would break them |
| `CAMPUS_BOT_DB` | `instance/campusbot.db` (`/data/campusbot.db` in Docker) | The SQLite file. Put it on persistent storage |
| `CAMPUS_BOT_SECURE_COOKIES` | `0` | Set `1` when the site is served over HTTPS: marks cookies `Secure` and sends `Strict-Transport-Security` |
| `CAMPUS_BOT_TRUST_PROXY` | `0` | Set `1` only behind **exactly one** reverse proxy: client addresses for the rate limiters come from `X-Forwarded-For`. Leave `0` otherwise, because the header can be forged |
| `CAMPUS_BOT_STORE_UNANSWERED` | `0` | Set `1` to keep the text of unanswered questions (redacted) for the admin to review |
| `CAMPUS_BOT_RATE_LIMIT` | 30 chat requests/minute/client | Raise it only for load tests |
| `WEB_CONCURRENCY`, `CAMPUS_BOT_THREADS`, `CAMPUS_BOT_BIND` | 2, 4, `0.0.0.0:8000` | gunicorn workers, threads per worker, bind address |

Generate a secret: `python -c "import secrets; print(secrets.token_hex(32))"`

## Without Docker

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements-prod.txt
export CAMPUS_BOT_SECRET=<your secret>
python main.py --create-admin yourname --db instance/campusbot.db     # asks for the password (12+ characters)
gunicorn -c gunicorn.conf.py wsgi:app
```

## With Docker

```bash
echo "CAMPUS_BOT_SECRET=$(python -c 'import secrets; print(secrets.token_hex(32))')" > .env
docker compose up -d --build
docker compose exec -it campusbot python main.py --create-admin yourname --db /data/campusbot.db
```

The compose file publishes the app on `127.0.0.1:8000` only, stores the database in the named volume `campusbot-data`
(mounted at `/data`), runs as an unprivileged user with a read-only root file system, and the image has a `HEALTHCHECK`
that calls `/healthz` (it returns 503 when the database cannot be read).

Back up the volume with the admin panel (Backup and restore) or by copying `campusbot.db` while the app is stopped.

> **Status of the Docker files:** `Dockerfile`, `.dockerignore` and `docker-compose.yml` were written for this project, but
> the machine used for development had the Docker client without a running daemon, so **the image was never built or run
> here**. The same commands were tested without Docker: gunicorn serving `wsgi:app` with a fresh database.

## TLS and the reverse proxy

gunicorn does not terminate TLS. Put nginx, Caddy or a cloud load balancer in front, serve HTTPS only, and set
`CAMPUS_BOT_SECURE_COOKIES=1` and (with one proxy) `CAMPUS_BOT_TRUST_PROXY=1`. The voice input feature needs a secure
context (HTTPS or `localhost`) in browsers.

## Honest production limits

- **SQLite** is a single-file database. With WAL mode, a busy timeout and a few workers it handled the load tests below, but
  it is not a clustered database: run one machine, one volume. Do not put the file on a network file system.
- **Rate limiters and login lockout counters live in each worker's memory.** With `WEB_CONCURRENCY=2` a client can make up
  to twice the configured number of requests. The admin lockout itself is stored in the database.
- The knowledge base is cached per worker and refreshed when its version number in the database changes.
- No e-mail, no SSO, no central log shipping, no metrics endpoint. Add them at the proxy or platform level if you need them.
- The campus data is a fictional demo. Replace `data/intents.json` (or import your own JSON in the admin panel) before real use.
- A database created by an earlier version keeps its old answers: V4 answers are only loaded into a **new** database. For an
  existing one, use Import / export in the admin panel (or `--import-kb data/intents.json`), which replaces the knowledge base
  (a history version is kept for rollback).

## Measured performance

See the "Performance" section of the README for the numbers and how to repeat them with `tests/load_test.py`.
