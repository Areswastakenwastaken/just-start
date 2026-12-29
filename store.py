"""PERSON 4: what we save. It stays on their own device: in files on a computer or phone, in the browser online."""
import json
import os
import sys
import threading
from collections import Counter
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit

import streamlit as st

import safe

# Everything is kept on their own device, and never in the project folder: OneDrive may copy that to the internet
FOLDER = Path(os.getenv("UNSTUCK_FOLDER") or Path.home() / "Unstuck")
FILE = FOLDER / "history.json"
LOCK = threading.RLock()  # only one save at a time, or two open tabs would mix up the file
INDIA = timezone(timedelta(hours=5, minutes=30))  # online servers use another time zone

STEP_POINTS = 5     # for each small step done
FINISH_POINTS = 35   # for finishing the whole task


# Online, everything about a visitor stays in their own browser, and our server never writes it to a file. This
# asks the browser for what it has kept. phone.keep_in_browser() gives it back each time the page is drawn.
ask_browser = st.components.v2.component("visitor", js="""
export default function({ setStateValue }) {
    const saved = {};
    for (const name of ["history", "list", "plan", "me", "subs"])
        try { saved[name] = JSON.parse(localStorage.getItem("unstuck." + name)); } catch {}
    setStateValue("saved", saved);
}""")


HERE_NAMES = ("localhost", "127.0.0.1")


def on_own_computer():
    """Is it really the owner, on the computer where it runs? The browser says which address it uses, and it could
    lie. So the name in the request and the place where it came from have to fit too."""
    asked_for = (st.context.headers or {}).get("Host", "localhost").rsplit(":", 1)[0]
    return (urlsplit(st.context.url or "").hostname in HERE_NAMES and asked_for in HERE_NAMES
            and st.context.ip_address is None)  # None means this same computer


def must_stay_out():
    """Someone else in the same Wi-Fi, who opened the app on your computer. They would use your key."""
    own_machine = os.name == "nt" or sys.platform == "darwin"  # our website runs on Linux
    return own_machine and not on_own_computer() and os.getenv("ALLOW_NETWORK") != "1"


def find_visitor():
    """Returns None on your own computer, and "online" for a visitor. Returns "" until the browser has answered,
    and then the page runs again."""
    if on_own_computer():
        return None
    saved = ask_browser(key="browser", on_saved_change=lambda: None).saved
    if saved is None:
        return ""
    st.session_state.saved = {name: value for name, value in dict(saved).items() if looks_right(name, value)}
    return "online"


def looks_right(name, value):
    """A browser can send anything, and a file can be damaged, so only take what has the right shape."""
    if name == "me":
        return isinstance(value, dict) and isinstance(value.get("facts"), list)
    if not isinstance(value, list) or not all(isinstance(one, str if name == "list" else dict) for one in value):
        return False
    needed = {"history": {"task", "blocker"}, "plan": {"id", "what", "kind", "minutes", "start", "by", "exact"},
              "subs": {"id", "name", "amount", "money", "often", "next", "was", "sure", "changes", "leaving"}}
    return all(needed.get(name, set()) <= set(one) for one in value)


def file_for(name):
    """history.json, history.list.json, history.plan.json and history.me.json, next to each other. Practice mode has
    its own files, or its ready-made examples would still be in their plans when they start for real."""
    file = FILE.with_name("practice.json") if os.getenv("MOCK") == "1" else FILE
    return file if name == "history" else file.with_name(f"{file.stem}.{name}.json")


def read(name, empty):
    """What we saved under this name, or empty if there is nothing."""
    if st.session_state.get("visitor"):
        return deepcopy(st.session_state.saved.get(name, empty))
    with LOCK:
        try:
            data = json.loads(safe.read(file_for(name)))
            if not looks_right(name, data):
                raise ValueError("not what we saved")
            return data
        except OSError:  # nothing yet
            return empty
        except ValueError:  # damaged, so keep it under another name and start again
            print("A saved file was damaged. Moved it to another name:", name)
            os.replace(file_for(name), file_for(name).with_suffix(".damaged.json"))
            return empty


def write(name, data):
    """Save this under its name. safe.py locks the file."""
    if st.session_state.get("visitor"):
        st.session_state.saved[name] = deepcopy(data)
        return
    with LOCK:
        safe.write(file_for(name), json.dumps(data, ensure_ascii=False, indent=2))


def lock_old_files():
    """Files from before we locked them. Saving them again is enough."""
    for name in ("history", "list", "plan", "me", "subs"):
        if file_for(name).exists() and not file_for(name).read_bytes().startswith(safe.MARK) and os.name == "nt":
            write(name, read(name, []))


def now():
    return datetime.now(INDIA).replace(tzinfo=None)


def load_history():
    return read("history", [])


def write_history(history):
    write("history", history)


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


def load_todos():
    return read("list", [])


def change_todos(add=(), remove=()):
    """Add new things to the end of the list, and take off the ones that are done."""
    with LOCK:
        before = load_todos()
        todos = before + [thing for thing in dict.fromkeys(add) if thing not in before]
        todos = [thing for thing in todos if thing not in remove]
        if todos != before:
            write("list", todos)


def load_schedule():
    return read("plan", [])


AFTER_SAVING = []  # what else has to happen, such as setting reminders on a phone


def save_schedule(schedule):
    write("plan", schedule)
    for also in AFTER_SAVING:
        also(schedule)


def load_subs():
    """Their subscriptions, see subs.py."""
    return read("subs", [])


def save_subs(subs):
    write("subs", subs)
    for also in AFTER_SAVING:
        also(load_schedule())


def load_me():
    """What the app has learned about them, see about_you.py."""
    return {"facts": [], "done": {}, "moved": {}, **read("me", {})}


def save_me(me):
    write("me", me)


def forget_me():
    write("me", {"facts": [], "done": {}, "moved": {}})


def count_excuses():
    """How often each excuse was used, such as {"after dinner": 2}."""
    # Sessions saved before excuse memory existed only have a "blocker"
    excuses = (h.get("excuse", h["blocker"]) for h in load_history())
    return Counter(excuse for excuse in excuses if excuse)  # None means a real struggle
