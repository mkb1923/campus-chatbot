# V5 development log
Baseline reconstructed from V4.1 ZIP (no upstream Git history). Original tests launched before edits.
Priority: deny by default, review sources before publication, use identical API and CLI policy, then browser and evaluation.

V4.1 baseline: 276/276 passed (82.548 s). Added additive evidence migration, isolated extraction, editor review, closed vocabulary and signed context binding. Initial compatibility run in progress. No external deployment.

Initial V5 compatibility run: 261 passed, 15 failed. Restored CLI log/validation behavior and seeded synthetic documents in isolated tests. Replaced expectations that unpublished editor text, demo announcements and custom fallback strings reach the public chat. Focused CLI, admin and API tests: 56 passed. New conversation workspace uses private history by default.

Browser: Chromium with Gunicorn passed private/history, theme, RTL, document publication and cited-answer flow. Added coverage counts, optional bounded suggestion ordering, 10 policy and evidence tests (passed). Starting combined suite.

## Release verification

- Combined suite passed 286/286. The final run in a fresh Python 3.12.16 environment with requirements-prod.txt took 89.471 s, with 0 failures, 0 errors and 0 skips. pip check and Ruff passed. V4 training validation returned 60 intents with 0 errors and 0 warnings.
- The first held-out run and the post-fix replay are in docs/evaluation.json and docs/recheck.json. Initial results were 30/32 intent matches, 14/14 redirects and 10/12 expected citations. The repeat was 32/32, 14/14 and 12/12. Replay API p95 was 21.271 ms at eight threads inside the Flask test client.
- Gunicorn and headless Chromium 158 passed the desktop, laptop, tablet, mobile, RTL, theme, history, source publication and citation journey without console errors. Nine screenshots are in docs/v5. The default browser download was unavailable, so the run used a separate Chromium executable via CHROMIUM_PATH. Microphone accuracy and installed voices were not verified.
- Checked ZIP integrity, compared the release tree to a fresh Git bundle clone and smoke-tested extracted demo startup, TR follow-up and redirection. The v5-release history contains local checkpoints only. The original identifying report, old notebook, personal README and legacy screenshots were excluded from distributed history. No external deployment or push.
- Remaining priorities are independent native-speaker evaluation, broader vocabulary and semantic retrieval with rejection calibration, verified campus data, separate editorial approval and production infrastructure checks. The admin console is mainly TR/EN with the new source form in English. V4 browser scripts are historical. Browser voice, real provider calls, Docker builds, Windows setup, live integrations, long-term retention enforcement and accessibility certification remain unverified or incomplete.
