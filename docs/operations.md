# Operations for V7

## Storage and updates

Start on a new instance/uskudar.db. Existing V5 data and environment files should remain separate. Back up the database including its sensitive admin data using a trusted SQLite backup, verify it with PRAGMA integrity_check and test restore into a separate directory with the same basename. Restore only trusted V6 or V7 backups. Stop writers before file replacement. Retain the original V5 folder for rollback.

On first start, src/uskudar.py inserts a complete catalog in a SQLite transaction and writes a seed marker. Restarting never overwrites edits or reintroduces deleted sources. Changing the bundled JSON does not update a previously initialized database. Use the editor for ongoing maintenance.

The existing editor accepts local TXT, Markdown, CSV, JSON, DOCX, PDF and saved HTML. For a correction use the same official URL, topic, language and overview facet. Upload a plain passage naming the subject, review it against the official source, choose one passage, confirm and publish. Publication retires the prior revision for that key. Review Turkish and English independently. A second URL with differing text creates a conflict and the assistant abstains. Delete obsolete versions only after backup. New topics beyond the catalog require code and vocabulary changes.

The dashboard reports live, draft and expired records. The source manager shows unanswered counts by topic without enabling raw text collection. Anonymous analytics and feedback remain available. The legacy benchmark describes the older training engine only.

## Optional source drift checks

Run the command from the project directory after first launch.

```powershell
.\.venv\Scripts\python.exe check_sources.py
```

For periodic checks this command can be scheduled locally using the same working directory. No task is installed. The checker contacts only the fixed HTTPS catalog URLs, refuses redirects, limits response size and accepts HTML or PDF. It stores hashes, status and UTC timestamps. It sends no student content. The first successful check establishes a comparison baseline, not proof that the summary is current. Subsequent differences stay flagged until an editor verifies the whole URL and acknowledges the version on a live document. Dynamic HTML can cause false alerts. A failed check does not alter the passages or extend their validity. A changed page is never automatically published. Review expiring material ahead of time. The listed dates are project review cutoffs, not university deadlines.

## Deployment

For a Linux WSGI trial install requirements-lock.txt and configure CAMPUS_BOT_SECRET with a private random value of at least 32 characters. Set CAMPUS_BOT_DB to an absolute path ending in uskudar.db. Start gunicorn -c gunicorn.conf.py wsgi:app. Use secure cookies behind HTTPS. Only enable proxy trust behind a single configured trusted proxy. Compose uses /data/uskudar.db. Create a local .env from .env.example and set the secret before docker compose up --build. Do not commit .env. The V5 CAMPUS_SOURCE_HOSTS and adviser variables cannot widen the V7 source list. The application has no need for internet access after installation except deliberate outbound features such as the checker, speech services and opening source links.

Use one controlled process for scheduled checks and an external request limiter for multiple workers. The local launcher binds to loopback. Do not expose the development server. Production deployment and Docker were not tested.
