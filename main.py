"""KampüsBot - a rule-based campus chatbot (SE307-95).

Usage:
    python main.py                 start a chat in the terminal
    python main.py --stats         show statistics from the conversation log
    python main.py --no-log        chat without writing to the log
    python main.py --data FILE     use another knowledge file
"""

import argparse
import sys
import uuid
from pathlib import Path

from src.bot import Chatbot
from src.conversation_log import ConversationLogger, log_statistics, read_log
from src.knowledge import load_knowledge

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DATA = BASE_DIR / "data" / "intents.json"
DEFAULT_LOG = BASE_DIR / "logs" / "conversation_log.jsonl"


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="Rule-based campus chatbot (Turkish / English).")
    parser.add_argument("--data", default=str(DEFAULT_DATA), help="path of the intents JSON file")
    parser.add_argument("--log", default=str(DEFAULT_LOG), help="path of the conversation log")
    parser.add_argument("--no-log", action="store_true", help="do not save the conversation")
    parser.add_argument("--stats", action="store_true", help="print log statistics and exit")
    return parser.parse_args(argv)


def print_stats(log_path):
    stats = log_statistics(read_log(log_path))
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


def chat(bot):
    print(bot.greeting())
    while True:
        try:
            message = input("\nSen/You > ")
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if bot.is_exit(message):
            break
        print("KampüsBot > " + bot.reply(message))
    print("Görüşürüz! / Goodbye!")


def main(argv=None):
    # Windows terminals sometimes use an old code page; make sure Turkish
    # letters print correctly.
    for stream in (sys.stdout, sys.stdin):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")

    args = parse_args(argv)
    if args.stats:
        print_stats(args.log)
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
