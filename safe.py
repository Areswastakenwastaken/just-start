"""Locks the key and everything that we save, so that nobody can read it from the files.

On Windows the lock belongs to your Windows account (this is called DPAPI, and browsers use it for passwords too).
Someone who copies the files, takes the disk out or uses another account sees only nonsense. On an Android phone
every app has its own locked folder already. On other computers only your own account may open the files.

To see what is in a locked file: python safe.py history.json"""
import ctypes
import json
import os
import re
import sys
import time
from pathlib import Path

from dotenv import dotenv_values

MARK = b"UNSTUCK-LOCKED-1\n"  # a locked file starts with this. Without it, it is an older one that was not locked
SECRETS = ("SARVAM_API_KEY", "GMAIL_ADDRESS", "GMAIL_APP_PASSWORD", "CALENDAR_LINK", "GITHUB_TOKEN", "MAIL_ADDRESS",
           "MAIL_APP_PASSWORD", "GITLAB_TOKEN", "TRELLO_KEY", "TRELLO_TOKEN", "NOTION_TOKEN", "LINEAR_KEY", "SLACK_TOKEN")


class Piece(ctypes.Structure):
    """How Windows wants to get and give data: how long it is, and where it is."""
    _fields_ = [("size", ctypes.c_uint32), ("place", ctypes.POINTER(ctypes.c_char))]


def ask_windows(command, data):
    """Let Windows lock or unlock data. The password for it is tied to the Windows account, and we never see it."""
    given, answer = Piece(len(data), ctypes.create_string_buffer(data, len(data))), Piece()
    # The 1 means: never show a window
    if not getattr(ctypes.windll.crypt32, command)(ctypes.byref(given), None, None, None, None, 1, ctypes.byref(answer)):
        raise ValueError("Windows can't open this. It was locked by another account or computer.")
    try:
        return ctypes.string_at(answer.place, answer.size)
    finally:
        ctypes.windll.kernel32.LocalFree(ctypes.cast(answer.place, ctypes.c_void_p))


def write(file, text):
    """Lock the text and save it. The new file is swapped in, so a crash can't leave half a file."""
    file.parent.mkdir(parents=True, exist_ok=True)
    data = text.encode("utf-8")
    new_file = file.with_suffix(".new.json")
    new_file.write_bytes(MARK + ask_windows("CryptProtectData", data) if os.name == "nt" else data)
    if os.name != "nt":
        new_file.chmod(0o600)  # only this account may read it
    for wait in (.02, .05, .1, .3, 0):
        try:
            return os.replace(new_file, file)
        except PermissionError:  # another program, such as a virus scanner, is looking at the file right now
            if not wait:
                raise
            time.sleep(wait)


def read(file):
    """The text of a file that we saved, locked or not. ValueError means that it is damaged or not ours."""
    data = file.read_bytes()
    if data.startswith(MARK):
        data = ask_windows("CryptUnprotectData", data[len(MARK):]) if os.name == "nt" else b""
    return data.decode("utf-8")


def load_keys(folder):
    """Put the saved keys where the app looks for them. Keys that someone wrote into the .env file in this folder are
    locked first, and then taken out of it."""
    file, env = folder / "keys.json", folder / ".env"
    keys = saved_keys(file)
    if os.name == "nt" and env.exists():
        written = {name: value for name, value in dotenv_values(env).items() if name in SECRETS and value}
        if written:
            save_keys(folder, written)
            keys = saved_keys(file)
            if all(keys.get(name) == value for name, value in written.items()):  # it is really safe, so now it can go
                lines = re.sub(rf"(?m)^\s*(?:export\s+)?({'|'.join(SECRETS)})\s*=.*$",
                               r"# \1 is locked in keys.json now. To change it, write it here again", env.read_text("utf-8-sig"))
                env.write_text(lines, encoding="utf-8")
    for name, value in keys.items():
        os.environ.setdefault(name, value)


def saved_keys(file):
    try:
        keys = json.loads(read(file))
        return {name: str(value) for name, value in keys.items() if name in SECRETS and value}
    except (OSError, ValueError, AttributeError):  # none yet, or it was locked on another computer
        return {}


def save_keys(folder, new, forget=()):
    """Add or change keys, and forget some. The others stay."""
    keys = {**saved_keys(folder / "keys.json"), **new}
    write(folder / "keys.json", json.dumps({name: value for name, value in keys.items() if name not in forget}))


if __name__ == "__main__" and len(sys.argv) > 1:
    if Path(sys.argv[1]).name == "keys.json":
        sys.exit("Keys are never shown.")
    print(read(Path.home() / "Unstuck" / sys.argv[1]))
