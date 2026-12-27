"""PERSON 4: saved history. Each person has their own JSON file."""
import json
import os
import re
import threading
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

import streamlit as st

FILE = Path(__file__).with_name("history.json")  # used when running on your own computer
LOCK = threading.RLock()  # only one save at a time, or two open tabs would mix up the file
INDIA = timezone(timedelta(hours=5, minutes=30))  # online servers use another time zone

STEP_POINTS = 5     # for each small step done
FINISH_POINTS = 35   # for finishing the whole task


# Asks the browser for this visitor's secret id, and makes one on the first visit. It is kept
# in the browser's own storage, because Streamlit's servers don't pass our cookies on.
ask_browser = st.components.v2.component("visitor", js="""
export default function({ setStateValue }) {
    let id = null;
    try { id = localStorage.getItem("visitor"); } catch {}
    if (!/^[0-9a-f]{32}$/.test(id ?? "")) {
        const numbers = crypto.getRandomValues(new Uint8Array(16));
        id = [...numbers].map(n => n.toString(16).padStart(2, "0")).join("");
        try { localStorage.setItem("visitor", id); } catch {}
    }
    setStateValue("id", id);
}""")


def find_visitor():
    """Returns this visitor's secret id, or None when running on your own computer.
    Returns "" until the browser has answered, and then the page runs again."""
    address = st.context.url or ""
    if address.startswith(("http://localhost", "http://127.0.0.1")):
        return None
    saved = ask_browser(key="browser", on_id_change=lambda: None).id or ""
    return saved if re.fullmatch("[0-9a-f]{32}", saved) else ""  # it becomes a file name


def my_file():
    """Online, everyone gets a separate file, so nobody sees another person's excuses."""
    visitor = st.session_state.get("visitor")
    return FILE.parent / "histories" / f"{visitor}.json" if visitor else FILE


def now():
    return datetime.now(INDIA).replace(tzinfo=None)


def load_history():
    file = my_file()
    with LOCK:
        if not file.exists():
            return []
        try:
            return json.loads(file.read_text(encoding="utf-8"))
        except ValueError:  # damaged, so keep it under another name and start again
            print("The history file was damaged. Moved it to", file.stem + ".damaged.json")
            os.replace(file, file.with_suffix(".damaged.json"))
            return []


def write_history(history):
    """Write a new file and then swap it in, so a crash can't leave half a file."""
    file = my_file()
    file.parent.mkdir(exist_ok=True)
    new_file = file.with_suffix(".new.json")
    new_file.write_text(json.dumps(history, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(new_file, file)


def save_session(task, blocker, excuse, step):
    """Save a new session straight away. Returns its position in the history."""
    with LOCK:
        history = load_history()
        history.append({
            "when": now().isoformat(timespec="minutes"),
            "task": task,
            "blocker": blocker,  # their exact words this time
            "excuse": excuse,    # the first wording of this excuse, or None for a struggle
            "step": step,
            "started": None,     # not known until they press a Stop button
            "rewards": [],       # points earned, each with the time they were earned
        })
        write_history(history)
        return len(history) - 1


def finish_session(position, step, started):
    """Fill in how the session ended."""
    with LOCK:
        history = load_history()
        if position < len(history):  # it is missing if the history was cleared meanwhile
            history[position].update(step=step, started=started)
            write_history(history)


def add_points(position, points):
    with LOCK:
        history = load_history()
        if position < len(history):
            history[position]["rewards"].append({
                "when": now().isoformat(timespec="minutes"),
                "points": points,
            })
            write_history(history)


def points_today():
    """Only today's points count, so there is a new star each morning."""
    today = now().date().isoformat()
    return sum(reward["points"]
               for session in load_history()
               for reward in session.get("rewards", [])  # old sessions have none
               if reward["when"].startswith(today))


def list_file():
    """The to-do list sits next to the history, so each visitor has their own."""
    file = my_file()
    return file.with_name(f"{file.stem}.list.json")


def has_list():
    return list_file().exists()


def load_todos():
    with LOCK:
        try:
            return json.loads(list_file().read_text(encoding="utf-8"))
        except (OSError, ValueError):  # no list yet, or a damaged one
            return []


def change_todos(add=(), remove=()):
    """Add new things to the end of the list, and take off the ones that are done."""
    with LOCK:
        before = load_todos()
        todos = before + [thing for thing in dict.fromkeys(add) if thing not in before]
        todos = [thing for thing in todos if thing not in remove]
        if todos == before:
            return
        file = list_file()
        file.parent.mkdir(exist_ok=True)
        new_file = file.with_suffix(".new.json")
        new_file.write_text(json.dumps(todos, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(new_file, file)


def schedule_file():
    file = my_file()
    return file.with_name(f"{file.stem}.plan.json")


def load_schedule():
    with LOCK:
        try:
            return json.loads(schedule_file().read_text(encoding="utf-8"))
        except (OSError, ValueError):  # none yet, or a damaged one
            return []


AFTER_SAVING = []  # what else has to happen, such as setting reminders on a phone


def save_schedule(schedule):
    for also in AFTER_SAVING:
        also(schedule)
    with LOCK:
        file = schedule_file()
        file.parent.mkdir(exist_ok=True)
        new_file = file.with_suffix(".new.json")
        new_file.write_text(json.dumps(schedule, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(new_file, file)


def me_file():
    file = my_file()
    return file.with_name(f"{file.stem}.me.json")


def load_me():
    """What the app has learned about them, see about_you.py."""
    with LOCK:
        try:
            return {"facts": [], "done": {}, "moved": {}, **json.loads(me_file().read_text(encoding="utf-8"))}
        except (OSError, ValueError):  # nothing yet, or a damaged file
            return {"facts": [], "done": {}, "moved": {}}


def save_me(me):
    with LOCK:
        file = me_file()
        file.parent.mkdir(exist_ok=True)
        new_file = file.with_suffix(".new.json")
        new_file.write_text(json.dumps(me, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(new_file, file)


def forget_me():
    with LOCK:
        me_file().unlink(missing_ok=True)


def count_excuses():
    """How often each excuse was used, such as {"after dinner": 2}."""
    # Sessions saved before excuse memory existed only have a "blocker"
    excuses = (h.get("excuse", h["blocker"]) for h in load_history())
    return Counter(excuse for excuse in excuses if excuse)  # None means a real struggle
