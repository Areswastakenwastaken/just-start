"""Installs the app on the virtual phone and uses it like a person. Used by GitHub, in practice mode."""
import re
import subprocess
import sys
import time
from pathlib import Path

SHOTS = Path("shots")
SHOTS.mkdir(exist_ok=True)


def adb(*what, raw=False):
    out = subprocess.run(["adb", *what], capture_output=True, timeout=120).stdout
    return out if raw else out.decode(errors="replace")


def shot(name):
    (SHOTS / f"{name}.png").write_bytes(adb("exec-out", "screencap", "-p", raw=True))


def places():
    """Every text on the screen, with its middle."""
    adb("shell", "uiautomator", "dump", "/sdcard/screen.xml")
    page = adb("shell", "cat", "/sdcard/screen.xml")
    found = []
    for node in re.findall(r"<node [^>]*>", page):
        text = " ".join(re.findall(r'(?:text|content-desc|hint)="([^"]+)"', node))
        box = re.search(r'bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', node)
        if text and box:
            left, top, right, bottom = map(int, box.groups())
            found.append((text, (left + right) // 2, (top + bottom) // 2))
    return found


def why_closed():
    """If the app is gone, Android knows the reason: a crash, too little memory, or that it hung."""
    print("Is it running:", adb("shell", "pidof", "app.unstuck").strip() or "no")
    print("In front:", [line.strip() for line in adb("shell", "dumpsys", "activity", "activities").splitlines()
                        if "ResumedActivity" in line][:2])
    print("How it ended:", adb("shell", "dumpsys", "activity", "exit-info", "app.unstuck")[:2500])
    print("Crashes:", adb("logcat", "-d", "-b", "crash")[-5000:])
    print("Memory:", adb("shell", "cat", "/proc/meminfo")[:160])
    print("Last errors:", adb("logcat", "-d", "-t", "300", "*:E")[-5000:])


def tap(text, wait=3, tries=20):
    for _ in range(tries):
        match = next((place for place in places() if text.lower() in place[0].lower()), None)
        if match:
            adb("shell", "input", "tap", str(match[1]), str(match[2]))
            time.sleep(wait)
            return
        time.sleep(2)
    shot("not_found")
    why_closed()
    print("On the screen:", [place[0] for place in places()][:40])
    raise SystemExit(f"Could not find: {text}")


try:
    print(adb("install", "-r", "-g", "Unstuck.apk"))
    adb("shell", "settings", "put", "global", "window_animation_scale", "0")
    adb("shell", "am", "start", "-n", "app.unstuck/.MainActivity")
    tap("without a key", wait=8, tries=40)
    shot("1_first")
    tap("Or type")
    adb("shell", "input", "text", "my%sgroup%sreport%sis%sdue%son%sFriday")
    adb("shell", "input", "keyevent", "66")
    time.sleep(6)
    shot("2_made")
    tap("My day")
    shot("3_day")
    print("alarms:", adb("shell", "dumpsys", "alarm").count("app.unstuck/.Reminder"))
    adb("shell", "input", "keyevent", "4")
    time.sleep(3)
    adb("emu", "sms", "send", "CityPower", "Your bill of 840 rupees is due on 5 January 2027")
    adb("shell", "cmd", "notification", "allow_listener", "app.unstuck/app.unstuck.Listener")
    time.sleep(3)
    tap("Catch me up")
    tap("phone's messages", wait=6)
    shot("4_messages")
    assert any("City Power" in place[0] for place in places()), "the SMS was not found"
    print("The app works on the phone")
finally:
    log = adb("logcat", "-d", "-s", "python.stdout:*", "python.stderr:*", "AndroidRuntime:E", "chromium:*")
    (SHOTS / "log.txt").write_text(log)
    print(log[-4000:])
    sys.stdout.flush()
