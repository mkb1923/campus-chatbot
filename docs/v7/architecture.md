# V7 architecture and migration

## Upgrade from V6

1. Stop V6 and keep the original folder. Make a consistent SQLite backup of instance/uskudar.db. Use SQLite backup if WAL files exist. Verify the copy with PRAGMA integrity_check.
2. Extract V7 separately. Copy only the backup into instance/uskudar.db before first launch. Protect this file as it may contain administrator records. Keep the database name. Create a fresh environment with Kurulum.cmd.
3. Run Baslat.cmd. On a seed6 database the single transaction adds only new release 7 topics, skipping existing keys. Deleted V6 records stay deleted. The seed7 marker makes restarts idempotent. Local modifications and expiration dates take precedence.
4. Start a fresh chat. Check the source dashboard and verify existing revisions. To roll back, stop the app and reopen the untouched V6 directory with its own database. Never run both versions on the same database.

## Routing and trust

The launcher binds loopback before opening a browser and probes /readyz on its own port. Flask accepts a session-bound signed state. The state includes topic and previous topic, supported faculty and degree hints, semester, pending question and recent topic IDs. No raw previous question is needed. Signed state is readable. Language changes and new web chats discard the prior context. A previously issued valid state may still be replayed in the same session until expiry.

The parser normalizes Turkish I, repeated letters, slang and inflections. Explicit topics override follow-ups. Duration requests follow a different path from forms, logs and insurance. Only Computer Engineering has department-specific internship routing. Metadata support is partial. Unknown years and departments cannot be assumed covered.

Unresolved questions can trigger local suggestion ranking using BM25, character trigrams and previous topic. The weights are heuristics. Similarity can propose a topic but cannot publish an answer. The final lookup requires a live reviewed record for the language and topic. The confidence flag describes available evidence, not a calibrated probability. No generative provider participates in the Üsküdar answer path.

## Optional CPU model

The default installation uses lexical suggestions. To try a trusted local multilingual E5 small model, install a compatible sentence-transformers package in the virtual environment and set the directory before startup.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-semantic.txt
$env:CAMPUS_EMBEDDINGS="C:\Models\multilingual-e5-small"
.\Baslat.cmd
```

Supply the complete model directory separately. No automatic downloads or remote model code. The dashboard shows the current worker's last ranking mode after an unresolved query. Missing packages or unavailable model files leave lexical ranking active. Model weights and optional inference have not been tested in this build.

## Review

Use the admin source manager to review unanswered topics and feedback. Reproduce issues with anonymized questions. Compare the relevant official page with the stored text, stage a local document, inspect its passages and approve only a verified revision. Re-run regression tests after edits. The source checker pauses between URLs and saves a history in uu_checks. It never publishes downloaded content. A hash change needs human review. Follow site restrictions and avoid duplicate scheduled runs. See [operations](../operations.md).
