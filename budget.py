"""Counts roughly what Sarvam costs each day, for all visitors together. There is no limit, unless you set DAILY_LIMIT.
Then the app switches to practice mode until midnight when it is reached, so nobody can use up the credits."""
import json
import os
import threading

from store import FOLDER, now

LIMIT = float(os.getenv("DAILY_LIMIT") or "inf")  # in rupees
FILE = FOLDER / "spending.json"  # only an amount, and nothing about anyone
LOCK = threading.RLock()  # visitors share this file, so only one may change it at a time

# Sarvam's prices in rupees, checked in December 2026
CHAT_IN, CHAT_OUT = 10 / 1_000_000, 25 / 1_000_000  # for each token, a piece of a word
SEE_IN, SEE_OUT = 35 / 1_000_000, 90 / 1_000_000    # Gemma 4, which looks at photos
PRISM = 4 / 1_000_000 / 2.5  # for each letter: about 2.5 letters make a token
LISTEN = 0.50 / 60           # for each second
SPEAK = 3 / 1000             # for each letter
OWN_VOICE = 2 / 1000         # for each letter
TRANSLATE = 2 / 1000         # for each letter
READ_PAGE = 0.50             # for each page


def spent_today():
    with LOCK:
        try:
            saved = json.loads(FILE.read_text(encoding="utf-8"))
            return saved["rupees"] if saved["day"] == now().date().isoformat() else 0
        except (OSError, ValueError, KeyError):  # no file yet, or a damaged one
            return 0


def add(rupees):
    """Call this after every paid request."""
    with LOCK:
        total = {"day": now().date().isoformat(), "rupees": spent_today() + rupees}
        FILE.parent.mkdir(parents=True, exist_ok=True)
        FILE.write_text(json.dumps(total), encoding="utf-8")


def add_chat(usage, price_in=CHAT_IN, price_out=CHAT_OUT):
    """Sarvam says how many tokens a chat reply used, with the hidden thinking included."""
    if usage:
        add(usage.prompt_tokens * price_in + usage.completion_tokens * price_out)


def used_up():
    return spent_today() >= LIMIT
