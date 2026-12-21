# Üsküdar edition · Verification report

Reviewed 21 December 2026. The uploaded V5 ZIP was byte-identical to the earlier release. Development started from its matching v5-release bundle on a separate v6 branch. No GitHub push or public deployment took place.

## Engineering changes

- Added data/uskudar.json, src/uskudar.py and a transactional first-run import into the reviewed evidence tables. The default local database is instance/uskudar.db. Legacy databases remain separate.
- Reused parameterized SQLite lookups, signed session binding, anonymous analytics, feedback, the editor and the existing frontend. The new profile prevents demo service pages from being served. Public replies only contain local reviewed summaries. A deployment must trust its editors.
- Added natural phrases, short forms, Turkish inflection support for common functional words, typo matching, contact and location routing, faculty-specific internship follow-ups and academic calendar pointers. Expired and conflicting material is withheld. Personal exam data is not accessible.
- Added the Windows installation and loopback launch scripts, source revision checks, host controls and review status in the document console. Monitoring is optional. No remote data is automatically published.

## Evidence and test scope

Run python -m unittest discover -s tests -t . from the root. The unchanged baseline passed 286 tests. V6 adds six unit/integration tests covering all bilingual seed records, revisions, expiry, deletion, poisoning prevention, state binding and source drift. The test suite intentionally exercises invalid inputs and exceptions.

Run python evaluate_uu.py for the fixed question collection. The data is authored for this project. The evaluator checks the primary topic and URL, plus equality with the catalog text for returned passages. Redirects require no citations. Multi-turn cases replay the prior signed state. These checks do not establish independent factual correctness, completeness or real-world response quality.

| Collection | First pass | After changes |
|---|---:|---:|
| Direct TR/EN questions | 356/430 | 430/430 |
| Off-topic and mixed requests across ten languages | 60/60 | 60/60 |
| Topic switches and follow-ups | 16/20 | 20/20 |
| Additional questions introduced after the first fixes | 26/40 | 40/40 |

The first 510 prompts exposed overly narrow phrasing for dates, insurance and location. Two Turkish prompts had English language hints in the original run. The hints were corrected without removing questions. The additional 40 prompts exposed missing inflections and registration synonyms. After those fixes all 550 cases became regression checks. The final result must not be used as a claim of perfect accuracy. See docs/uu-first.json, docs/uu-recheck.json, docs/uu-new.json and docs/uu-final.json. The last run used 570 sequential in-process Flask requests including context setup. It measured median 1.081 ms and p95 1.494 ms on the Linux test host. This excludes network and browser time.

Gunicorn and Chromium 158 with Playwright passed the local conversation, theme, mobile, English, redirect, login and source console checks with no console errors. Seven actual captures are under docs/v6. Reproduce with python -m tests.browser_v6 on Linux with Playwright and Chromium. CHROMIUM_PATH optionally selects a local executable. Ruff passed.

## Limitations and priorities

The public source snapshot comes from official pages linked in docs/sources.md. The live CLI probe could not reach the BT site from this execution environment. Hash change and failure handling passed with local fixtures. Verify external reachability and review all alerts before enabling periodic checks. Windows CMD execution, Docker builds, real student acceptance, speech recognition and hosted infrastructure were not verified. No API keys or live student information are included.

Next priorities are fresh questions collected with consent, student affairs review of the summarized procedures, broader faculty coverage and refreshed source deadlines. Specific course times, full campus transport details, personal eligibility and all program-specific exceptions are outside the verified scope.

## Final package

Fresh Linux virtual environment, Python 3.12.16. The final suite passed 292/292 in 83.267 seconds with 0 failures, errors or skips. ZIP validation and bundle cloning matched all 158 files. The extracted app passed Turkish placement follow-ups, refusal, finals routing and a CLI password-help smoke check.
