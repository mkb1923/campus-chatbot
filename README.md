# Campus Chatbot V8 FINAL · Üsküdar University Edition

Independent student project for public university information. The university has not endorsed this application. It cannot see private OBS accounts, personal grades or individual exam registrations.

**[Türkçe kurulum, geçiş, test sonuçları ve bilinen sınırlamalar](docs/V8_RAPOR.md)**

Full setup downloads MiniLM once. Check /api/diagnostics for Campus V8, uskudar-8 and model_ready. The **V8 FINAL** label below the composer shows which engine is available. If you see an older layout, stop the previous server, launch from the new directory and use the exact URL printed by that process.

![Campus student support portal](docs/final/desktop.png)

[Mobile](docs/final/mobile.png) · [Settings](docs/final/settings.png) · [Admin](docs/final/admin.png) · [Original UI](docs/final/before.png) · [Changes](CHANGELOG.md)

## Portal controls

Choose a topic to submit a question. Enter sends a message and Shift+Enter inserts a line break. On narrow screens open the menu to access topics and settings. Official resource links open in new tabs.

Use the gear for automatic, light or dark appearance, text size, language, reply sounds and speech. The theme also applies to administration. Display and audio preferences use localStorage. Browser voice capabilities vary by device. Restore defaults resets personalization and retains chats. Delete removes the selected conversation after confirmation. Only enable local history on a trusted device. Turning off local history removes the saved copy.

The frontend uses local CSS, JavaScript and original vector drawings. It has no frontend build step.

## Windows quick start

Extract the entire ZIP into **a new folder**. Keep V6 and V7 separate. See [upgrade and rollback](docs/V8_RAPOR.md) before moving data. Open the folder containing the following files.

1. Run **Kurulum.cmd** once. It selects an installed Python 3.13, 3.12 or 3.11 and creates a local virtual environment. Installation needs internet access. If Python is missing, install one of these versions first.
2. Run **Baslat.cmd**. The local browser opens at [127.0.0.1:5055](http://127.0.0.1:5055). Keep the console open and stop it with Ctrl+C. If busy, the launcher tries 5056 through 5059. Use the address printed in the console. Run `Baslat.cmd --no-browser` to skip opening a tab.
3. Look for **V8 FINAL**. Try “Staj nasıl yapılır?”, “Bilgisayar mühendisliği” and “Hangi belgeler gerekiyor?” in sequence. Then switch to “Kütüphane saatleri” and “Peki hafta sonu?”.

No demo seeding, host variable or API key is required. The Windows launchers use the directory of the script even when started from another working directory. They were reviewed on Linux. Native Windows execution still needs confirmation.

### Manual PowerShell alternative

Run from the folder containing main.py. Substitute your installed Python version if necessary.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-semantic.txt
.\.venv\Scripts\python.exe install_model.py
.\.venv\Scripts\python.exe launch.py
```

### Linux and macOS

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt -r requirements-semantic.txt
python install_model.py
python launch.py
```

Open the same local address. Run python main.py for terminal chat. The default SQLite file is instance/uskudar.db. The V8 profile is activated by the basename uskudar.db. A custom path must retain that basename. Other database names use the original V5 profile for compatibility. A previous demo.db is never imported.

## How answers work

The release includes **51 topics, 102 Turkish and English summaries and 35 public source URLs**. The [catalog](data/uskudar.json) contains each original URL, review date, editorial expiry, topic and both summaries. Read the [source register](docs/sources.md) before using date-sensitive answers. These are paraphrases reviewed for this project. They do not certify current university policy.

A question is normalized, matched against bilingual phrases, limited Turkish inflection patterns and typo candidates, then resolved using the topic, pending question and supported department context. Signed state is bound to the browser session. Unclear requests elicit clarification, missing evidence is flagged, and unrelated requests are redirected. A new explicit subject takes precedence over an earlier topic. Public factual answers use reviewed passages with short context prompts and include source links. The application abstains when evidence expires, conflicts or is absent. It does not ask a model to write institutional claims. The optional V5 adviser stays outside the V8 answer path.


The chat interface offers ten languages. The supplied factual answers are Turkish and English. The remaining locales offer limited greetings, redirection and source lookup where an editor has supplied material. Optional browser speech can depend on external browser services. History is local and opt-in. Previously saved messages may retain old text. Use a new conversation to check the current answer.

## Administration and verification

Create a local administrator in the same environment. Follow the password prompt.

```powershell
.\.venv\Scripts\python.exe main.py --create-admin editor1
```

Open [the source manager](http://127.0.0.1:5055/admin/documents). Legacy intent previews, examples and quality scores are separate from V8 answers. V4 demo service routes are disabled in the Üsküdar profile. Use [operations](docs/operations.md) for revision, backup and optional source monitoring.

- [Evaluation report](PROGRESS.md) and [test questions](tests/uu_cases.txt)
- [Privacy and security](SECURITY.md) and [contributing](CONTRIBUTING.md)

### Limits

The application is a controlled vocabulary assistant. A matched topic can provide general guidance while leaving a specific detail unresolved. The evaluation includes user-reported failures and authored questions. See the [retrieval design and CPU model](docs/V8_RAPOR.md). The application has no live timetable synchronization, student authentication, private record access or automated decision authority. Verify deadlines and room changes at the original source. For historical documentation see [V5](docs/v5-readme.md).
