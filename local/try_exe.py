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

def has_webview2():
    """Windows 11 has this part, which our window needs. GitHub's computers may not have it."""
    import winreg
    place = r"Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}"
    for root, path in ((winreg.HKEY_LOCAL_MACHINE, rf"SOFTWARE\WOW6432Node\{place}"), (winreg.HKEY_CURRENT_USER, rf"SOFTWARE\{place}")):
        try:
            with winreg.OpenKey(root, path) as key:
                if winreg.QueryValueEx(key, "pv")[0] not in ("", "0.0.0.0"):
                    return True
        except OSError:
            pass
    return False


def our_window():
    """WebView2 tells us on this port which page it shows."""
    try:
        return '"title": "Unstuck"' in urllib.request.urlopen("http://127.0.0.1:9333/json", timeout=2).read().decode()
    except OSError:
        return False  # it is not open yet


def browser_window():
    """Without WebView2 it opens an Edge or Chrome window without an address bar."""
    ask = "Get-CimInstance Win32_Process -Filter \"Name='msedge.exe' OR Name='chrome.exe'\" | ForEach-Object CommandLine"
    found = subprocess.run(["powershell", "-NoProfile", "-Command", ask], capture_output=True, text=True).stdout
    return "--app=http://127.0.0.1" in found


if os.name == "nt":
    name, look = ("The window", our_window) if has_webview2() else ("No WebView2 here, so the Edge window", browser_window)
    program = start(WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS="--remote-debugging-port=9333")
    try:
        end = time.time() + 90
        while not look():
            assert time.time() < end and program.poll() is None, f"{name} did not open. The program ended with {program.poll()}"
            time.sleep(0.5)
        print(name, "works")
    finally:
        stop(program)
