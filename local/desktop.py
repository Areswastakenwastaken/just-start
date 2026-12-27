"""Unstuck as a desktop app. Start it with: python local/desktop.py

It starts the small local server and opens a window without an address bar. The window belongs to Edge or
Chrome, which every Windows computer has, so nothing else has to be installed."""
import os
import shutil
import subprocess
import sys
import threading
import webbrowser
from pathlib import Path

if sys.stdout is None:  # the .exe has no terminal to print to
    sys.stdout = sys.stderr = open(os.devnull, "w")
sys.path.insert(0, str(Path(getattr(sys, "_MEIPASS", Path(__file__).parent))))
import server

BROWSERS = [
    r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe",
    r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe",
    r"%ProgramFiles%\Google\Chrome\Application\chrome.exe",
    r"%LocalAppData%\Google\Chrome\Application\chrome.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
]


def find_browser():
    found = [path for path in map(os.path.expandvars, BROWSERS) if Path(path).exists()]
    return found[0] if found else shutil.which("google-chrome") or shutil.which("chromium")


def main():
    folder = Path(os.environ.get("UNSTUCK_FOLDER") or Path.home() / "Unstuck")  # history, schedule and key
    folder.mkdir(exist_ok=True)
    _, address = server.start(folder, port=int(os.environ.get("UNSTUCK_PORT", "0")))
    browser = find_browser()
    if os.environ.get("UNSTUCK_NO_WINDOW"):  # for tests
        Path(os.environ["UNSTUCK_NO_WINDOW"]).write_text(address)
        threading.Event().wait()
    elif browser:
        # Its own profile, so that the program waits here until the window is closed
        subprocess.run([browser, f"--app={address}", f"--user-data-dir={folder / 'window'}", "--window-size=1100,760",
                        "--no-first-run", "--autoplay-policy=no-user-gesture-required"])
    else:
        webbrowser.open(address)
        input("Unstuck is open in your browser. Press Enter here to close it.")


if __name__ == "__main__":
    main()
