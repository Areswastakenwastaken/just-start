"""Starts Unstuck.exe without a window, in practice mode, and tells it a problem. Used by GitHub."""
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

folder = Path(tempfile.mkdtemp())
program = subprocess.Popen(sys.argv[1:], env={**os.environ, "MOCK": "1", "UNSTUCK_NO_WINDOW": str(folder / "address.txt"),
                                              "UNSTUCK_FOLDER": str(folder)})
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
    program.kill()
