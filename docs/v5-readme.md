> Historical V5 reference. For the Üsküdar edition use the [V6 guide](../README.md).

# Campus Chatbot V5

A university help desk built with Flask and SQLite. A student can ask about academic procedures, follow up about a particular service and inspect the source behind an answer. Public chat quotes reviewed passages. When evidence is missing, expired or contradictory, it says so.

![Campus assistant in light mode](v5/light.png)

## Try the fictional campus

Use Python 3.11–3.13. The release was tested with Python 3.12 on Linux. From the extracted project directory in Windows PowerShell, run the following once.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe demo.py
```

Start the demo each time with these commands.

```powershell
$env:CAMPUS_SOURCE_HOSTS="example.invalid"
.\.venv\Scripts\python.exe main.py --web --db instance/demo.db
```

On Linux or macOS, use the following equivalent commands.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python demo.py
CAMPUS_SOURCE_HOSTS=example.invalid python main.py --web --db instance/demo.db
```

Open [the local app](http://127.0.0.1:5000). Select Türkçe, ask “Kütüphane kaçta açılıyor?” and then “Peki hafta sonu?” Try “Bana bir hikâye yaz” to check redirection. The 14 demo passages are synthetic. The reserved example.invalid references identify fixtures and do not open university websites. The seed command refuses to overwrite an existing demo database.

![Expanded reference](v5/citation.png)

## Configure real content

Use a separate database. In the same Windows environment, replace the host example with the exact approved university hostname. An empty allowlist disables institutional answers.

```powershell
$env:CAMPUS_SOURCE_HOSTS="replace-this.invalid"
.\.venv\Scripts\python.exe main.py --create-admin editor1
.\.venv\Scripts\python.exe main.py --web
```

Open [/admin/documents](http://127.0.0.1:5000/admin/documents). Enter the official HTTPS URL, title, language, topic, question type and exclusive expiry date. Upload an authorized local copy. Read the original institutional publication and check the selected passage before publishing. The passage must name the topic and answer the question type directly. A webpage import uses saved HTML. The server makes no source URL requests.

Uploading a revised document under the same URL, language, topic and question type creates a draft. Publishing retires the prior revision. Deleting a document also deletes its passages. Deletion does not reactivate older versions. Reimport the original to restore it after deletion. Use separate versions per question type. The same procedure works for approved location information.

The V4 editor, quality benchmarks and public service pages remain available for legacy workflows. Their demo content does not populate V5 responses. The V4 preview is a training tool. Test actual replies in the chat page. The legacy map is illustrative. Remove or restrict the demo service routes before an institutional rollout.

## What has been tested

- The public interface offers ten locales, browser language selection, Arabic RTL, private in-memory chat by default, optional local history, renaming, deletion, search, feedback, retry and browser-dependent speech controls.
- TR/EN have the widest vocabulary. Other languages have localized prompts, greetings, limited topic and follow-up lexicons. Provide evidence in each language. Neither translation nor intent coverage has received native review across all locales.
- See [the engineering guide](v5-engineering.md), [deployment](v5-operations.md), [verification log](../V5_PROGRESS.md), [security](../SECURITY.md) and [contributing](../CONTRIBUTING.md).
- Browser captures include [dark mode](v5/dark.png), [mobile](v5/mobile.png), [RTL](v5/rtl.png), [admin](v5/admin.png) and [document review](v5/documents.png).

This is a prototype for evaluation. It has no access to personal grades, student records, live schedules or external ticket dispatch. No API key is required for core operation.
