# Architecture and boundaries

```mermaid
flowchart TD
  Browser --> Flask
  Flask --> Policy
  CLI --> Policy
  Policy --> SQLite
  Editor --> RBAC
  RBAC --> Parser
  Parser --> Draft
  Draft --> Review
  Review --> SQLite
  Flask --> Analytics
  Policy --> Suggestions
  Suggestions --> Adviser
```

The V4.1 archive contained a Flask factory, SQLite migrations, roles, signed feedback, redacted logs, a TR/EN rule engine, Docker and 276 tests. It included demo responses and live notes that were unsuitable as evidence. The V5 public entry points use src/policy.py. The original src/bot.py supports historical benchmarks and admin previews only.

```mermaid
flowchart TD
  Input --> Normalize
  Normalize --> Vocabulary
  Vocabulary -->|Unknown| Redirect
  Vocabulary -->|Greeting| Welcome
  Vocabulary -->|Recognized| Context
  Context -->|Ambiguous| Clarify
  Context --> Index
  Index -->|Missing or expired| Abstain
  Index -->|Different passages| Conflict
  Index -->|Consistent| Extract
  Extract --> Citation
```

Unicode normalization and longest phrase matching map synonyms to canonical service and question keys. Unmatched vocabulary fails closed except for bounded spelling correction. One signed previous topic can resolve a short follow-up. New explicit topics override it. The state signer binds the topic to the browser session. Unknown requests clear the current topic. At most two topics with the same question type can be answered together. Missing evidence for either blocks the combined answer.

The SQLite composite index selects language, topic, facet, publication state and validity. Host authorization is checked again at read time. Exact passage disagreement triggers abstention even when phrasing is equivalent. Lexical title overlap breaks ties between identical answers. The confidence flag describes evidence availability, not a calibrated probability. This is controlled vocabulary retrieval with extractive answers. Dense embeddings, free text generation, OCR and automated verification of the source website are absent.

## API

GET /locales returns translation keys. GET /api/config includes the legacy training catalogue. GET /healthz checks the database connection. GET /readyz checks the evidence table.

POST /api/chat accepts JSON with message (1–300 characters), language (one locale code), state (empty for a new thread), and private (true to suppress optional text logging). Keep cookies and the returned state together. The browser always supplies a language. Automatic text detection without a hint is limited to TR/EN. Each reply has a reason, intent list, exact text, source records and follow-up suggestions. Each source includes the official URL, title, locator, revision, expiry, topic, facet and body.

```json
{"message":"Library hours","language":"en","state":"","private":true}
```

POST /api/feedback takes the feedback token in token and a rating of 1 or -1. A later vote replaces the earlier vote. POST /api/reset clears cookie context and invalidates earlier topic tokens for this browser. Local histories must also be removed on the device. API errors use 400 for invalid payloads, 413 for size and 429 for rate limiting. The admin form uses server-side sessions, role checks and CSRF on POST.

## Evaluation

Run python evaluate_v5.py on Linux with the application requirements installed. The first fixed synthetic set is in tests/holdout_v5.tsv. The columns are language, expected intent, expected source facet and query. A dash represents an absent intent or absent evidence. There are 12 answerable questions, six campus questions without evidence and 14 unrelated or mixed requests. Evaluation checks normalized intent, expected URL and section, literal membership of the extracted answer in approved passages and redirect reason. It cannot prove the original document is true. Separate development cases appear in tests/test_v5.py.

The initial run in evaluation.json scored 30/32 intents, 10/11 citation precision, 10/12 citation recall, 14/14 redirects and zero unsupported extracts. A location paraphrase selected the overview and two Turkish expressions were missed. General vocabulary corrections were then checked on the same set. The recheck in recheck.json is regression evidence, not fresh held-out accuracy. No statistical claim about real university traffic follows from this sample.

The script measures app factory startup on a new and existing temporary database after imports, seed transactions, plain text parsing, 500 indexed lookups and 256 Flask test-client requests over eight threads. Memory is peak process RSS. It excludes network, TLS, speech and optional provider time. The CPU description is the host label, not dedicated capacity.
