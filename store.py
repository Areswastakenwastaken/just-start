"""PERSON 4: saved history. One JSON file is enough to begin with."""
import json
from collections import Counter
from datetime import datetime
from pathlib import Path

FILE = Path(__file__).with_name("history.json")

STEP_POINTS = 10     # for each small step done
FINISH_POINTS = 50   # for finishing the whole task


def load_history():
    if not FILE.exists():
        return []
    return json.loads(FILE.read_text(encoding="utf-8"))


def write_history(history):
    FILE.write_text(json.dumps(history, ensure_ascii=False, indent=2),
                    encoding="utf-8")


def save_session(task, blocker, excuse, step):
    """Save a new session straight away. Returns its position in the history."""
    history = load_history()
    history.append({
        "when": datetime.now().isoformat(timespec="minutes"),
        "task": task,
        "blocker": blocker,  # their exact words this time
        "excuse": excuse,    # the first wording of this excuse, used for counting
        "step": step,
        "started": None,     # not known until they press a Stop button
        "rewards": [],       # points earned, each with the time they were earned
    })
    write_history(history)
    return len(history) - 1


def finish_session(position, step, started):
    """Fill in how the session ended."""
    history = load_history()
    history[position]["step"] = step
    history[position]["started"] = started
    write_history(history)


def add_points(position, points):
    history = load_history()
    history[position]["rewards"].append({
        "when": datetime.now().isoformat(timespec="minutes"),
        "points": points,
    })
    write_history(history)


def points_today():
    """Only today's points count, so the rocket is back on Earth each morning."""
    today = datetime.now().date().isoformat()
    return sum(reward["points"]
               for session in load_history()
               for reward in session.get("rewards", [])  # old sessions have none
               if reward["when"].startswith(today))


def count_excuses():
    """How often each excuse was used, such as {"after dinner": 2}."""
    # Sessions saved before excuse memory existed only have a "blocker"
    return Counter(h.get("excuse", h["blocker"]) for h in load_history())
