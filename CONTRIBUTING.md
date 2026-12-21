# Contributing

Use Python 3.12 and a disposable database. Install requirements-dev.txt. Run ruff check . and python -m unittest discover -s tests -t . before opening a change. For the Linux browser suite install requirements-prod.txt and playwright, run python -m playwright install chromium and python -m tests.browser_v5. CHROMIUM_PATH may point to a compatible local executable. Screenshots use synthetic data.

Include both positive and negative tests for vocabulary changes. Keep held-out prompts separate from development examples. Never route fallback text, model output, legacy rich text or unreviewed documents into the chat. Check Arabic direction, keyboard access and both themes.

Dependencies are installed separately. Flask, Werkzeug, Jinja2, MarkupSafe, Click, itsdangerous and pypdf use BSD-family licenses. Blinker and Gunicorn use MIT. defusedxml uses PSFL. Consult package distributions for full notices. The frontend uses system fonts, project SVG and CSS. The release captures use the local synthetic demo. No project-wide redistribution license was supplied in the source archive. Confirm rights before public distribution.

For the Üsküdar edition, use python evaluate_uu.py and python -m tests.browser_v6. Archive first-run results before changing the parser. Update source URLs, review dates, topic aliases and both language summaries together. Do not infer personal records or use public exam snapshots to state a student's assigned time.
