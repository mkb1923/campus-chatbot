# KampüsBot: Rule-Based Campus Chatbot

**Course:** SE307 Programming with Python · Fall 2026–27
**Topic code:** SE307-95   ·   **Working as:** Individual

## Members

| Name | Student no. | GitHub username |
|---|---|---|
| Mustafa Kemal Bozkurt | 240201018 | @mkb1923 |

## What the project does

KampüsBot is a terminal chatbot that answers common student questions about a campus: library and cafeteria hours, the shuttle, Wi-Fi, Student Affairs, course registration, exams, printing, lost and found, parking, clubs and more. It does not use any AI service. Every question it understands and every answer it gives is stored in a JSON file (`data/intents.json`). The bot matches the user's message against **regular-expression patterns and keywords** and picks the best-scoring topic. It works in **Turkish and English**, also understands Turkish typed without Turkish letters ("kutuphane kacta acik"), gives **fallback answers** when it does not understand, and writes every turn to a **conversation log**. A statistics option reads the log to show the most asked topics and the questions the bot could not answer.

## How to install and run

Only the Python standard library is used (Python 3.9 or newer), so there is nothing to install.

```bash
git clone https://github.com/mkb1923/campus-chatbot.git
cd campus-chatbot
python main.py                  # start chatting
python main.py --stats          # statistics from the conversation log
python main.py --no-log         # chat without saving the conversation
python -m unittest discover -s tests -t .   # run the tests
```

Type `yardım` / `help` to see the topics and `çıkış` / `exit` to quit.

The notebook `notebooks/project.ipynb` (course template) shows the same program step by step. It can be opened in Google Colab (**File → Open notebook → GitHub**) and run with **Runtime → Run all**.

## Example output

```
Sen/You > kutuphane kacta acik
KampüsBot > Kütüphane hafta içi 08:00–23:00, hafta sonu 10:00–20:00 arası açık. ...

Sen/You > Where can I print?
KampüsBot > There are card printers at the library entrance and on the 2nd floor of B Block. ...

Sen/You > hava nasıl
KampüsBot > Hmm, emin olamadım. Örneğin 'kütüphane kaçta açılıyor?' gibi sorabilirsin.
```

```
$ python main.py --stats
Messages:         6
Fallback rate:    50%
Most asked topics:
   greeting           1
   library_hours      1
Most common questions the bot could not answer:
   hava nasil                               1
```

## Data

| Data / file | Source (link) or "created by us" | Licence / terms of use |
|---|---|---|
| `data/intents.json`: patterns, keywords and answers for 21 topics | Created by me. The campus ("Demo Kampüs"), its hours, prices and room names are **fictional** | Own work |
| `logs/conversation_log.jsonl` | Created by the program while chatting (not in the repository) | — |

> No real people's personal data, passwords or health records are stored. The bot never asks for personal data. E-mail addresses and long numbers typed by a user are replaced with `[e-mail]` / `[number]` before the log is written.

## Folder structure

```
├── README.md
├── requirements.txt          # no external packages needed
├── main.py                   # entry point: chat loop, --stats, command-line options
├── data/
│   └── intents.json          # the knowledge base: topics, patterns, keywords, answers, fallbacks
├── src/
│   ├── text_utils.py         # Turkish-aware lower-casing, normalising, tokenising
│   ├── knowledge.py          # loads and validates intents.json, builds Intent objects
│   ├── matcher.py            # scores every intent (regex + keywords) and picks the best
│   ├── language.py           # guesses Turkish or English for each message
│   ├── bot.py                # Chatbot class: language → match → answer / fallback → log
│   └── conversation_log.py   # JSON Lines log, redaction of personal data, statistics
├── tests/                    # 45 unit tests (unittest)
├── docs/
│   └── design_notes.md       # design decisions, used when writing the report
├── notebooks/
│   └── project.ipynb         # notebook from the course template
├── reports/
│   └── final_report.pdf
└── logs/                     # created at run time, ignored by git
```

## Who did what

| Member | Main responsibilities | Main files / parts |
|---|---|---|
| @mkb1923 | Whole project: design, knowledge base, matching, language detection, logging, tests, report and video | all files |

## External code, libraries and AI tools

| What | Used for | Where |
|---|---|---|
| Python standard library (`re`, `json`, `argparse`, `unittest`, `collections`, `dataclasses`, `pathlib`) | regular expressions, JSON, command line, tests, counting | all files |
| Claude (Anthropic), an AI assistant | Wrote the project structure, the code, the knowledge base, the tests, this README, the notebook and a draft of the report, following my topic and the course rules | all files |

## Reports and video

- Final report: [`reports/final_report.pdf`](reports/final_report.pdf)
- Presentation video: <link — added at the final>
