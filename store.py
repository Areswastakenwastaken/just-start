"""PERSON 4: saved history. One JSON file is enough to begin with."""
import json
from datetime import datetime
from pathlib import Path

FILE = Path(__file__).with_name("history.json")


def load_history():
    if not FILE.exists():
        return []
    return json.loads(FILE.read_text(encoding="utf-8"))


def save_session(task, blocker, step, started):
    history = load_history()
    history.append({
        "when": datetime.now().isoformat(timespec="minutes"),
        "task": task,
        "blocker": blocker,
        "step": step,
        "started": started,
    })
    FILE.write_text(json.dumps(history, ensure_ascii=False, indent=2),
                    encoding="utf-8")
