"""KampüsBot - a rule-based campus chatbot (SE307-95).

Usage:
    python main.py                 start a chat in the terminal
    python main.py --stats         show statistics from the conversation log
    python main.py --no-log        chat without writing to the log
    python main.py --data FILE     use another knowledge file
    python main.py --validate      check the knowledge file for problems
    python main.py --clear-log     delete the conversation log (asks first, --yes skips)
    python main.py --web           start the web interface (needs Flask)
    python main.py --create-admin NAME        create an administrator (asks for a password)
    python main.py --reset-admin-password NAME
    python main.py --export-kb FILE / --import-kb FILE   copy the web database knowledge to/from JSON
"""

from __future__ import annotations

import argparse
import sys
import uuid
from pathlib import Path
from typing import Optional, Sequence

from src.bot import Chatbot
from src.conversation_log import ConversationLogger, clear_log, log_files, log_statistics, read_log
from src.knowledge import load_knowledge
from src.richtext import to_plain
from src.validate import validate_knowledge

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DATA = BASE_DIR / "data" / "intents.json"
DEFAULT_DB = BASE_DIR / "instance" / "campusbot.db"
DEFAULT_LOG = BASE_DIR / "logs" / "conversation_log.jsonl"


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Rule-based campus chatbot (Turkish / English).")
    parser.add_argument("--data", default=str(DEFAULT_DATA), help="path of the intents JSON file")
    parser.add_argument("--log", default=str(DEFAULT_LOG), help="path of the conversation log")
    parser.add_argument("--no-log", action="store_true", help="do not save the conversation")
    parser.add_argument("--stats", action="store_true", help="print log statistics and exit")
    parser.add_argument("--validate", action="store_true", help="check the knowledge file and exit")
    parser.add_argument("--clear-log", action="store_true", help="delete the conversation log and exit")
    parser.add_argument("--yes", action="store_true", help="do not ask for confirmation (with --clear-log)")
    parser.add_argument("--web", action="store_true", help="start the web interface")
    parser.add_argument("--host", default="127.0.0.1", help="web interface host (default 127.0.0.1)")
    parser.add_argument("--port", type=int, default=5000, help="web interface port (default 5000)")
    parser.add_argument("--db", default=str(DEFAULT_DB), help="SQLite database of the web interface")
    parser.add_argument("--log-conversations", action="store_true",
                        help="web only: also write a redacted text log of the messages (off by default)")
    parser.add_argument("--create-admin", metavar="NAME", help="create an administrator account and exit")
    parser.add_argument("--reset-admin-password", metavar="NAME", help="set a new password for an administrator and exit")
    parser.add_argument("--export-kb", metavar="FILE", help="write the database knowledge base to a JSON file and exit")
    parser.add_argument("--import-kb", metavar="FILE", help="replace the database knowledge base with a JSON file and exit")
    return parser.parse_args(argv)


def _open_db(path: str):
    from src.db import init_db
    return init_db(path)


def run_db_command(args: argparse.Namespace) -> int:
    """Administrator and knowledge-base commands that work on the SQLite database."""
    import getpass
    import json

    from src import auth, kbstore
    conn = _open_db(args.db)
    try:
        if args.create_admin or args.reset_admin_password:
            name = args.create_admin or args.reset_admin_password
            password = getpass.getpass("Password (at least 12 characters): ")
            if password != getpass.getpass("Repeat password: "):
                print("Error: the passwords do not match.", file=sys.stderr)
                return 1
            try:
                if args.create_admin:
                    auth.create_admin(conn, name, password)
                    print("Administrator '{}' created. Sign in at /admin after starting --web.".format(name.strip()))
                else:
                    row = conn.execute("SELECT id FROM admin_users WHERE username = ?", (name.strip(),)).fetchone()
                    if row is None:
                        print("Error: no such administrator.", file=sys.stderr)
                        return 1
                    auth.set_password(conn, row["id"], password)
                    print("Password changed; all sessions of this administrator were signed out.")
            except auth.AuthError as error:
                print("Error: " + "; ".join(error.problems), file=sys.stderr)
                return 1
            return 0
        if args.export_kb:
            kbstore.seed_from_json(conn, args.data)
            data = kbstore.export_data(conn, include_disabled=True)
            Path(args.export_kb).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print("Wrote {} intents to {}.".format(len(data["intents"]), args.export_kb))
            return 0
        try:
            data = json.loads(Path(args.import_kb).read_text(encoding="utf-8"))
            kbstore.import_data(conn, data)
        except (OSError, ValueError) as error:
            print("Error: " + str(getattr(error, "problems", error)), file=sys.stderr)
            return 1
        print("Knowledge base imported.")
        return 0
    finally:
        conn.close()


def run_validate(data_path: str) -> int:
    """Print the knowledge-base check. Returns the exit code."""
    try:
        knowledge = load_knowledge(data_path)
    except ValueError as error:
        print("Error: " + str(error), file=sys.stderr)
        return 1
    errors, warnings = validate_knowledge(knowledge)
    for message in errors:
        print("ERROR   " + message)
    for message in warnings:
        print("WARNING " + message)
    print("{} intents checked: {} error(s), {} warning(s).".format(
        len(knowledge.intents), len(errors), len(warnings)))
    return 1 if errors else 0


def run_clear_log(log_path: str, assume_yes: bool) -> int:
    """Delete the log after a confirmation. Returns the exit code."""
    files = log_files(log_path)
    if not files:
        print("There is no conversation log to delete.")
        return 0
    if not assume_yes:
        try:
            answer = input("Delete {} log file(s) next to {}? [y/N] ".format(len(files), log_path))
        except (EOFError, KeyboardInterrupt):
            answer = ""
        if answer.strip().lower() not in ("y", "yes", "e", "evet"):
            print("Cancelled. Nothing was deleted.")
            return 1
    print("Deleted {} log file(s).".format(clear_log(log_path)))
    return 0


def print_stats(log_path: str) -> None:
    stats = log_statistics(read_log(log_path, include_backups=True))
    if stats["messages"] == 0:
        print("The log is empty. Chat with the bot first.")
        return
    print("Messages:        ", stats["messages"])
    print("Sessions:        ", stats["sessions"])
    print("Fallback rate:    {:.0%}".format(stats["fallback_rate"]))
    print("Languages:       ", stats["languages"])
    print("Most asked topics:")
    for tag, count in stats["top_intents"]:
        print("   {:<18} {}".format(tag, count))
    print("Most common questions the bot could not answer:")
    for text, count in stats["top_unanswered"] or [("(none)", 0)]:
        print("   {:<40} {}".format(text[:40], count))


def chat(bot: Chatbot) -> None:
    print(bot.greeting())
    while True:
        try:
            message = input("\nSen/You > ")
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if bot.is_exit(message):
            break
        reply = bot.respond(message)
        print("KampüsBot > " + to_plain(reply.text))
        if reply.kind == "fallback" and reply.suggestions:
            label = "Dene / Try: " if reply.language == "tr" else "Try: "
            print("            " + label + " | ".join(reply.suggestions))
    print("Görüşürüz! / Goodbye!")


def main(argv: Optional[Sequence[str]] = None) -> int:
    # Windows terminals sometimes use an old code page; make sure Turkish
    # letters print correctly.
    for stream in (sys.stdout, sys.stdin):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")

    args = parse_args(argv)
    if args.create_admin or args.reset_admin_password or args.export_kb or args.import_kb:
        return run_db_command(args)
    if args.stats:
        print_stats(args.log)
        return 0
    if args.validate:
        return run_validate(args.data)
    if args.clear_log:
        return run_clear_log(args.log, args.yes)
    if args.web:
        try:
            from src.webapp import create_app
        except ImportError:
            print("Error: the web interface needs Flask. Install it with: pip install flask",
                  file=sys.stderr)
            return 1
        try:
            app = create_app(data_path=args.data, db_path=args.db,
                             log_path=args.log if args.log_conversations and not args.no_log else None)
        except ValueError as error:
            print("Error: " + str(error), file=sys.stderr)
            return 1
        print("Development server (Flask). For production use gunicorn: see docs/deployment.md", file=sys.stderr)
        app.run(host=args.host, port=args.port, debug=False)
        return 0

    try:
        knowledge = load_knowledge(args.data)
    except ValueError as error:
        print("Error: " + str(error), file=sys.stderr)
        return 1

    logger = None if args.no_log else ConversationLogger(args.log, uuid.uuid4().hex[:8])
    chat(Chatbot(knowledge, logger=logger))
    return 0


if __name__ == "__main__":
    sys.exit(main())
