# V7 checkpoints
V6 baseline 30e8b94. Local launcher now waits for HTTP readiness and offers browser-free startup. Docker host port 5055. No external deployment.
Added five bilingual topics with additive migration, structured state, local suggestion ranking and field tests. Chromium 158 and four new tests passed. Full suite and held-out scoring pending.

## Evaluation on 21 December 2026

All measurements used the lexical engine on Linux. The original 550 scenarios were available during development. The V7 sets were authored separately after routing changes and were not used to tune the engine. They are small internal checks, not independent human validation.

| Set | Result |
|---|---|
| V6 compatibility | 547/550 against original expectations |
| Turkish and English single topic | 301/303 TR and 126/127 EN |
| Previous context | 20/20 |
| Out of scope across ten locales | 60/60 redirected |
| Additional legacy questions | 40/40 |
| Reported V6 failures | 9/9 assertions passed in test_field |
| New holdout in scope | 15/24 correct intent and matching cited passage, 9/24 false rejections |
| New holdout out of scope | 0/6 answered |
| Separate Turkish spelling set | 8/10 correct, two rejected |
| Returned citation URLs in new sets | 24/24 corresponded to catalogue topic URLs |

The three legacy differences are bare AKTS and ECTS clarification and department internship duration routing. Inspect [legacy results](docs/v7/legacy.json) and [new misses](docs/v7/holdout.jsonl). The legacy harness checks exact text as well as routing. The new harness checks the requested topic, stored passage and URL. These checks cannot establish real-world factual accuracy or whether a passage addresses every detail. No independent factual accuracy percentage is available.

The legacy run took 570 in-process HTTP requests including setup turns. Median was 1.009 ms and p95 was 1.382 ms. Holdout median was 1.19 ms and p95 was 1.63 ms. These exclude network overhead, browser rendering and model startup. Run python evaluate_uu.py and python evaluate_v7.py with fresh data. Expiry intentionally changes results over time.

## Verification and remaining work

Chromium 158 passed python -m tests.browser_v7 with Gunicorn on desktop and mobile emulation. The test covers theme persistence, follow-ups, redirection, language, administration and layout. A separate live launcher run with port 5055 occupied served the home page on 5056 with --no-browser. Native Windows, Docker, external dependency auditing and embedding performance remain unverified.

The catalogue reached 48 topics across 35 URLs. Five topics were added. No attempt was made to fill the 150 target with duplicates. The inherited catalogue was not fully re-audited. The graduation credit reference is historical. Exact Computer Engineering internship days remain unconfirmed. Additional academic years, department coverage, flexible phrasing, confidence calibration and false rejection analytics remain open. Existing dashboards cannot infer why a student disliked an answer.

Final Python 3.12.16 run passed all 297 tests in 81.228 seconds with python -m unittest discover -s tests -t . Ruff passed.

## V8 · 2026-12-21
- Replayed the 14 field prompts through real Chromium on an isolated V7 database. 10 passed, 4 redirected. CLI and web use the same scoped engine when configured for uskudar.db. An unmatched token discarded the whole parse. The V7 installer did not provision a model. No evidence of a stale process on the user device was available.

- Implemented Turkish token recovery, bounded Damerau-Levenshtein matching, BM25 and character features, local multilingual MiniLM with batched CPU inference and integrity-checked model files. Added three reviewed records from the linked undergraduate regulation. Seed 8 preserves earlier records and intentional removals. CPU model initialized successfully.

- Wired V8 into startup, diagnostic status and visible engine label. Added scope and multi-intent checks, version handshake and browser assertions. Freeze runtime for comparison.

- Final comparison frozen at runtime 6ce113c. 301 Python tests passed. Browser passed 25/25 in both modes. V7, lexical V8 and hybrid V8 matched 5, 31 and 34 out of 50 primary intents. Native Windows and complete factual re-audit remain open. See docs/V8_RAPOR.md and raw outputs.
