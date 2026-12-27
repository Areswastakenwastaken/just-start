"""Tries Unstuck.exe in practice mode: first without a window, and then with it. Used by GitHub."""
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

folder = Path(tempfile.mkdtemp())


def start(**settings):
    return subprocess.Popen(sys.argv[1:], env={**os.environ, "MOCK": "1", "UNSTUCK_FOLDER": str(folder), **settings})


def stop(program):
    if os.name == "nt":  # Unstuck.exe starts a second program, so stop both
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(program.pid)], capture_output=True)
    program.kill()


program = start(UNSTUCK_NO_WINDOW=str(folder / "address.txt"))
try:
    for _ in range(120):
        time.sleep(0.5)
        if (folder / "address.txt").exists():
            break
    address = (folder / "address.txt").read_text()
    base, key = address.split("/?key=")

    def send(event):
        request = urllib.request.Request(f"{base}/event", json.dumps(event).encode(), {"Cookie": f"unstuck={key}"})
        return urllib.request.urlopen(request, timeout=60).read().decode()
    first = send({})
    assert "What do you need sorted?" in first.replace("</span> <span", "").replace("&#x27;", "'") or "Or type, or add a file" in first
    answer = send({"key": "answer_task", "value": {"text": "my group report is due on Friday", "files": []}})
    assert "Why bees matter" in answer and "went wrong" not in answer, answer[-500:]
    print("The program works:", len(answer), "letters came back")
finally:
    stop(program)

if os.name == "nt":  # without its own window it would quietly open a browser, so ask the window what it shows
    program = start(WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS="--remote-debugging-port=9333")
    try:
        pages = ""
        for _ in range(60):
            time.sleep(0.5)
            try:
                pages = urllib.request.urlopen("http://127.0.0.1:9333/json", timeout=2).read().decode()
            except OSError:
                continue  # it is not open yet
            if '"title": "Unstuck"' in pages:
                break
        assert '"title": "Unstuck"' in pages, f"the window did not open: {pages[:500]}"
        print("The window works")
    finally:
        stop(program)
