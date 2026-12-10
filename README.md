# KampüsBot: a rule-based campus assistant (Turkish / English)

A bilingual campus chatbot with a terminal client, a polished web chat, a role-based admin panel, campus service pages and an
interactive (fictional) campus map. **It is not an AI language model and calls no external API**: it matches messages against
regular-expression patterns and keywords from an editable knowledge base, so every answer can be traced to a rule.

Course project for SE307 Programming with Python (Fall 2026–27), topic SE307-95, individual work. All campus facts
(hours, prices, buildings) are **fictional demo data** and the interface says so.

![Welcome screen](docs/screenshots/welcome-light.png)

| Structured answer (dark) | Admin dashboard | Campus map |
|---|---|---|
| ![Structured answer](docs/screenshots/chat-structured-dark.png) | ![Admin dashboard](docs/screenshots/admin-dashboard-light.png) | ![Campus map](docs/screenshots/campus-map.png) |

More screenshots (all captured from the running app with Chromium): [`docs/screenshots/`](docs/screenshots/), including phone
and tablet sizes and the dark theme.

## Features

**Chat engine (CLI and web)**
- Turkish and English, detected per message; Turkish typed without Turkish letters; suffix forms ("kütüphanedeki").
- Typo tolerance based on the words of the knowledge base, synonym groups, negation ("otopark değil kütüphane"), out-of-domain
  detection, several questions in one message, follow-ups ("peki hafta sonu?"), elaboration after a topic ("how do I apply?"),
  clarification questions for ambiguous or very general words, small talk, an honest answer to "are you an LLM?".
- Calibrated confidence (high / medium / low) from the match score, the runner-up, coverage and typo correction.
- **Structured answers** (V4): headings, information rows (hours, office), steps, bullet lists (required documents), notices and
  links to site pages. Answers stay plain text with a tiny line syntax (`src/richtext.py`); the web page builds DOM nodes
  from it (never HTML), and the CLI prints readable text.

**Web chat**
- Welcome dashboard with service cards, several conversations (rename, search, export TXT/JSON, delete), copy, regenerate,
  helpful / not helpful, light / dark theme, responsive layout from phone to 1920 px, always-visible message box.
- **Voice** (V4, optional): speech-to-text with a microphone button (permission handling, listening indicator, privacy notice,
  fallback message) and read-aloud for answers, using the browser's Web Speech API. No paid service. See *Voice* below.
- **Campus map** at `/map` (V4): interactive SVG with clickable buildings, search, category filters, building details and an
  "Ask in chat" link. Clearly labelled fictional.
- Privacy by design: conversations live only in the browser (localStorage). The server stores anonymous statistics only.

**Campus service pages**: announcements, academic calendar, events, searchable FAQ, support tickets (random ticket number that
is also the tracking secret), all managed from the admin panel.

**Admin panel** (`/admin`, English and Turkish)
- scrypt passwords, CSRF tokens, login throttling and lockout, idle and absolute session expiry, audit log.
- Roles `super_admin`, `editor`, `analyst`, enforced on the server for every request.
- Intent editor with validation before publishing, preview, version history and rollback, JSON import / export, categories and
  settings, analytics (real data only, CSV export), chatbot quality dashboard (runs the benchmarks on the live knowledge base),
  backup and restore, user management.

## Architecture

```mermaid
flowchart LR
  subgraph Browser
    UI[Chat UI: app.js, voice.js] -->|POST /api/chat| API
    MAP[Map page: map.js]
    LS[(localStorage conversations)]
    UI --- LS
  end
  subgraph Server[Flask app, gunicorn in production]
    API[webapp.py: chat API, security headers] --> BOT[bot.py: state, follow-ups, multi-intent]
    BOT --> M[matcher.py: patterns, keywords, typos, confidence]
    BOT --> RT[richtext.py: structured answers]
    ADM[admin.py: roles, CSRF, audit] --> KB
    PUB[public_pages.py: announcements, calendar, events, FAQ, tickets, map]
  end
  M --> KB[(SQLite: knowledge base, versions, analytics, tickets, users)]
  PUB --> KB
  CLI[main.py terminal chat] --> J[data/intents.json]
  J -. seeds first start .-> KB
```

## Quick start

The core (terminal chat, matching, validation) needs only Python 3.10+. Flask is needed for the web interface.

```bash
git clone https://github.com/mkb1923/campus-chatbot.git
cd campus-chatbot
python main.py                       # terminal chat (type 'help' or 'exit')
pip install -r requirements.txt      # Flask, for the web interface
python main.py --web                 # http://127.0.0.1:5000  (development server)
```

Admin account (no default account exists; the password is asked twice and must have 12+ characters):

```bash
python main.py --create-admin yourname
# then open http://127.0.0.1:5000/admin
```

Other commands:

```bash
python main.py --validate                  # check data/intents.json
python main.py --stats                     # statistics from the CLI conversation log
python main.py --export-kb kb.json         # database knowledge base -> JSON
python main.py --import-kb kb.json         # JSON -> database (validated first)
python -m unittest discover -s tests -t .  # all tests
pip install -r requirements-dev.txt && ruff check .
```

The web database (`instance/campusbot.db`) is created and filled from `data/intents.json` on the first start; afterwards the
database is the source of the web app (use the admin import or `--import-kb` to load a changed JSON file).

Example (terminal, real output):

```
Sen/You > burs başvurusu nasıl yapılır
KampüsBot > Burs başvurusu
  Başvuru: Her dönem başında
  İlgili ofis: Burs Ofisi

Gerekli belgeler
  • Güncel öğrenci belgesi
  • Transkript
  ! Tarihler ve koşullar için güncel duyuruları kontrol edin. (Demo bilgi.)
  → Duyurular (/announcements)
```

## Docker and production

`python main.py --web` is Flask's **development server**: use it for local work only. For serving, use gunicorn with
`wsgi.py` (it refuses to start without a `CAMPUS_BOT_SECRET`):

```bash
pip install -r requirements-prod.txt
export CAMPUS_BOT_SECRET=$(python -c "import secrets; print(secrets.token_hex(32))")
gunicorn -c gunicorn.conf.py wsgi:app
```

A `Dockerfile`, `.dockerignore` and `docker-compose.yml` (non-root user, read-only root file system, SQLite on the named volume
`/data`, `/healthz` health check) are included:

```bash
echo "CAMPUS_BOT_SECRET=$(python -c 'import secrets; print(secrets.token_hex(32))')" > .env
docker compose up -d --build
docker compose exec -it campusbot python main.py --create-admin yourname --db /data/campusbot.db
```

> The Docker files were **not built or run** during development (no Docker daemon was available). The gunicorn setup was
> tested directly. Environment variables, TLS, proxy settings and production limits: [`docs/deployment.md`](docs/deployment.md).

## NLP evaluation

All numbers come from running `src/benchmark.py` on this repository. A case counts as correct if the expected topic was
answered (or the bot correctly fell back / asked a clarification question). "Wrong with high confidence" counts incorrect
answers that were marked high confidence.

| Set | Cases | V3 engine | V4 engine | Wrong with high confidence (V4) |
|---|---|---|---|---|
| Development (`benchmark.json`) | 520 | 505 = 97.1 % | **508 = 97.7 %** | 0 |
| Held-out V3 (`benchmark_heldout.json`) | 115 | 101 = 87.8 % | **104 = 90.4 %** | 0 |
| Final (`benchmark_final.json`) | 134 | 109 = 81.3 % | **128 = 95.5 %** | 0 |

How the final set was made, honestly:

- `benchmark_final.json` was written **before any V4 engine change**, and its labels were never edited. It covers short-word
  typos, suffixes, compound questions, context follow-ups, topic switching, ambiguity, negation, out-of-domain and mixed TR/EN
  messages, and "recommendation" style questions.
- After the first run I **did read its failures** and improved the engine and the keyword lists (the changes are general:
  four-letter words are no longer "corrected" by substitution, a polite opener no longer hides the real question, short
  elaboration questions after a topic, a clarification question for very general words, some missing keywords such as
  `wireless`, `stj`, "part time job"). So the 95.5 % is **no longer a clean held-out score**: it is a before/after
  comparison on a set that guided the fixes (V4 and again V4.1). The 81.3 % baseline was measured before tuning. None of the three sets is an independent evaluation any more.
- V4.1 added clarification questions for the one-word messages "kayıt", "card", "belge", "ders" (plus "kart", "document", "course", "registration"), a `park` keyword, and nothing else in the engine. An experiment that answered "I don't know" for weak keyword matches containing unknown words was **rejected**: it lost 6 correct development answers.
- By category on the final set: ambiguous 8/8 (the four generic words were added after seeing them fail), the remaining failures are listed below.

Known failures: "how to change a car tire" and "araba lastiği nasıl değiştirilir" are answered with the parking topic (low
confidence) because "car/araba" is a parking keyword; "kütüphanedeki çalışma odaları" returns library hours; the compound question
"otopark ve servis saatleri" only answers the shuttle; "transcirpt nasıl alırım" and "yurt istemiyorum burs istiyorum" are not
handled as labelled. On the development set 12 cases still fail (for example "ders kyıdı ne zaman", "lost certificate",
"cüzdanımı kaybetitm"). Only clarification questions are offered between two topics, and for a few generic words.
Reproduce: `python -c "from src import benchmark; from src.knowledge import load_knowledge as l; print(benchmark.format_report(benchmark.run(l('data/intents.json'), benchmark.load_cases('data/benchmark_final.json'))))"`.

## Voice

Voice uses the browser's **Web Speech API** (`SpeechRecognition` and `speechSynthesis`); there is no server component and no paid
service. The microphone button asks for consent with a privacy notice on first use (in Chromium-based browsers the audio is sent
by the browser to the vendor's recognition service; this site only receives the text you send). Recognised text is put into
the message box, nothing is sent automatically. If the browser has no support, the button says so and typing keeps working.
The `Permissions-Policy` header allows the microphone for this site only.

**Voice quality (V4.1):** the gear button opens settings for a Turkish voice, an English voice and the speaking speed (0.6x to 1.5x), saved in the browser. By default the best available voice is chosen (names like Natural, Neural, Online, Premium, Google are preferred; compact or eSpeak voices last). Spoken text has no formatting marks, and time ranges, "7/24", percentages and slashes are turned into words. The Listen button toggles stop and restart. Which voices exist depends entirely on the browser and operating system.

**What was tested:** the UI flow (consent, listening state, filling the message box, permission denied, unsupported browser,
read-aloud call, mobile layout) in Chromium with a **mocked** Speech API (`tests/browser/voice_mock.js`, `tests/browser/voice_settings.js`). **Not tested:** real
speech recognition quality, real microphones, Firefox, Safari, Edge or mobile browsers. Support differs between browsers.

## Security and privacy design

Audited for V4 (see `tests/test_security_v4.py` and `tests/test_v3_admin.py` for the regression tests):

- **Authentication and sessions**: scrypt hashes, no default account, login throttling plus account lockout, server-side sessions
  with idle and absolute expiry, `HttpOnly` + `SameSite=Strict` admin cookies, `Secure` + HSTS when enabled.
- **Authorization**: roles checked on the server for every admin request; denied attempts are audited.
- **CSRF**: token on every admin POST, same-origin check on every POST.
- **XSS**: strict CSP (`script-src 'self'`, no inline scripts or styles), Jinja auto-escaping, DOM text nodes in the chat; answer
  links are limited to an allow-list of site paths.
- **SQL injection**: parameterised queries only; tests send injection strings to the public inputs.
- **Tickets**: random 40-bit codes, strict format check, 5 new tickets / hour / address, **ticket look-ups limited to 30 / 10 min**
  (added in V4), `Cache-Control: no-store`, text escaped in the admin panel.
- **Uploads**: 1 MB limit everywhere except backup restore; restore validates the SQLite header, integrity and schema, makes a
  safety copy first. CSV exports neutralise spreadsheet formulas.
- **Privacy**: no accounts for visitors, no message text on the server by default, anonymous analytics only, best-effort
  redaction of e-mail, numbers, IBAN and similar patterns before any optional log.
- **Dependencies**: `pip-audit -r requirements-prod.txt` (run on 10 Dec 2026 against the versions pip resolves that day) reported
  "No known vulnerabilities found". This is a point-in-time result; repeat it before deploying.
- **Backups**: the safety copy made before a restore is written with owner-only permissions (`0600`, folder `0700`); backup files contain
  password hashes, so keep them private.

Limits: single-process in-memory rate limiters, no 2FA, backups contain password hashes, redaction is pattern based.

## Performance

Measured on the development machine (a shared cloud container, so absolute numbers vary), gunicorn 2 workers x 4 threads,
SQLite, loopback network, `tests/load_test.py` (chat questions plus a support-ticket write every 10th request):

| Concurrent clients | Chat requests | Requests/s | p50 | p95 | p99 | Errors |
|---|---|---|---|---|---|---|
| 1 | 300 | 240 | 3.7 ms | 5.2 ms | 6.5 ms | 0 |
| 8 | 1,200 | 523 | 13.5 ms | 20.5 ms | 27.3 ms | 0 |
| 32 | 1,920 | 421 | 64 ms | 82 ms | 88 ms | 0 |

All 3,420 chat requests returned HTTP 200. The ticket writes in the same run were mostly answered `429` on purpose: the
public form allows 5 new tickets per hour per address, which also shows the limiter working under load.

The engine alone answers the 134-case final set in about 0.1 s in total. Concurrent writes from 16 threads (1,600 tickets) to one
SQLite file produced no lock errors and no lost rows. These are small tests on one machine, not a capacity guarantee.

## Tests and quality

| Check | Result |
|---|---|
| Unit and integration tests (`python -m unittest discover -s tests -t .`) | 276 tests, all pass on Python 3.13, 3.12 and 3.11 (web tests are skipped when Flask is missing) |
| `ruff check .` | no findings |
| `python main.py --validate` | 60 intents, 0 errors, 0 warnings |
| Browser checks (Playwright / Chromium, `tests/browser/`) | five viewports (1920x1080, 1440x900, 1280x800, 768x1024, 390x844), light and dark, public and admin pages: no console errors |

The browser scripts are not part of the unit-test run (they need Playwright and a running server). Not tested: Firefox,
Safari, screen readers.

## Project structure

```
main.py  wsgi.py  gunicorn.conf.py  Dockerfile  docker-compose.yml  requirements*.txt  pyproject.toml
data/       intents.json (60 topics) and the three benchmark files
src/        bot.py matcher.py knowledge.py text_utils.py language.py richtext.py   engine
            db.py kbstore.py auth.py roles.py analytics.py backup.py quality.py   storage, security, quality
            webapp.py admin.py admin_extra.py admin_i18n.py campus.py public_pages.py   web
web/        templates/ (chat, public pages, admin) and static/ (app.js voice.js map.js css, icons)
tests/      unit tests, tests/browser/ (Playwright scripts), tests/load_test.py
docs/       deployment.md, design_notes.md, screenshots/
reports/    final_report.pdf
```

## Limitations

- Rule-based: phrasings no pattern or keyword covers are not understood; ambiguous one-word messages are weak spots (see above).
- Conversations live in the browser only; they do not sync between devices.
- The map is a schematic of a fictional campus, not navigation. Opening hours and places are demo data.
- Voice depends on browser support and was only tested with a mock.
- Rate limiters are per process; SQLite means one machine and one volume.
- A database created by an older version keeps the old answers until you import the new knowledge base.
- Tested with Python 3.11, 3.12 and 3.13 (full suite run on each). The minimum supported version is 3.10 and `.github/workflows/ci.yml` lists 3.10–3.13, but
  3.10 and the CI workflow itself were not run locally.
- Docker files were not built here.

## Roadmap

Shared rate limiter (for several machines), pagination and search for tickets, more complete accessibility testing with a
screen reader, a larger independently written test set, optional PostgreSQL support, real campus data import.

## Author and credits

**Author:** Mustafa Kemal Bozkurt ([@mkb1923](https://github.com/mkb1923)), individual coursework. Design, topic, knowledge base
content and decisions are the author's.

**AI disclosure:** the code, tests, documentation and interface of this project were written with **Claude (Anthropic)**, an AI
assistant, working from the author's topic and requirements, over several versions (V1 to V4). No AI model runs inside the
product: the chatbot itself is rule-based.

## External code, libraries and AI tools

| What | Used for | Where |
|---|---|---|
| Python standard library (`re`, `json`, `sqlite3`, `hashlib.scrypt`, `secrets`, `argparse`, `unittest`, `collections`, `dataclasses`, `pathlib`) | regular expressions, JSON, database, password hashing, command line, tests | all files |
| Claude (Anthropic), an AI assistant | Wrote the project structure, the code, the knowledge base, the tests, this README, the notebook and a draft of the report, following my topic and the course rules. In later rounds it also wrote the log hardening, validation, typo tolerance, follow-up/ambiguity handling, the web interface, and the V2 platform (SQLite layer, admin panel, analytics, chat UI redesign, extra tests) | all files |
| Flask (BSD-3-Clause licence; brings Jinja2, Werkzeug, itsdangerous) | Web server, templates and signed tokens for the web interface only (not needed for the terminal chatbot) | `src/webapp.py`, `src/admin.py` |
| Ruff | Linting in development and CI only | `pyproject.toml`, `.github/` |

## Data

| Data / file | Source (link) or "created by us" | Licence / terms of use |
|---|---|---|
| `data/intents.json`: patterns, keywords, answers, example questions, follow-ups and categories for 60 topics, plus `benchmark.json` and `benchmark_heldout.json` | Created by me. The campus ("Demo Kampüs"), its hours, prices and room names are **fictional** and the web app labels them as demo data | Own work |
| `instance/campusbot.db` (SQLite) | Created by the program on the first web start (not in the repository) | — |
| `logs/conversation_log.jsonl` | Created by the CLI while chatting, or by the web app only with `--log-conversations` (not in the repository) | — |

> No real people's personal data, passwords or health records are stored. The bot never asks for personal data. E-mail addresses, links, IBANs, phone/card/student numbers, passwords and "my name is …" phrases typed by a user are replaced with placeholders (`[e-mail]`, `[number]`, `[secret]`, …) before the log is written. This is best-effort pattern matching, not a guarantee: users are still told not to share personal data.

## Reports

- Final report: [`reports/final_report.pdf`](reports/final_report.pdf)
- Design notes (Turkish, with the V4 changes): [`docs/design_notes.md`](docs/design_notes.md)
## 🌐 Live Demo

[Launch CampusBot](https://campus-chatbot-feup.onrender.com)

The first request may take up to a minute
due to free hosting cold starts.
