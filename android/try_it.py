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
    for _ in range(5):  # it often fails while the star moves, and then the old picture would still be there
        adb("shell", "rm", "-f", "/sdcard/screen.xml")
        adb("shell", "uiautomator", "dump", "/sdcard/screen.xml")
        page = adb("shell", "cat", "/sdcard/screen.xml")
        if "<node " in page:
            break
        time.sleep(1)
    found = []
    for node in re.findall(r"<node [^>]*>", page):
        text = " ".join(re.findall(r'(?:text|content-desc|hint)="([^"]+)"', node))
        if not text and 'class="android.widget.EditText"' in node:
            text = "text box"  # Android doesn't tell us the grey hint in it
        box = re.search(r'bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', node)
        if text and box:
            left, top, right, bottom = map(int, box.groups())
            found.append((text, (left + right) // 2, (top + bottom) // 2))
    return found


def running():
    """The number that Android gave our app, or "" if it is closed."""
    return adb("shell", "pidof", "app.unstuck").strip()


def on_screen(text, tries=6):
    for _ in range(tries):
        if any(text.lower() in place[0].lower() for place in places()):
            return True
        time.sleep(2)
    return False


def in_front():
    return any("ResumedActivity" in line and "app.unstuck/" in line
               for line in adb("shell", "dumpsys", "activity", "activities").splitlines())


def lost_a_part():
    """True if Android's reason for the last time that our app ended is "dependency died"."""
    ends = adb("shell", "dumpsys", "activity", "exit-info", "app.unstuck").split("ApplicationExitInfo #")[1:]
    ours = [end for end in ends if re.search(r"process=app\.unstuck reason", end)]
    return bool(ours) and "reason=12" in ours[0]


def why_closed():
    """If the app is gone, Android knows the reason: a crash, too little memory, or that it hung."""
    print("Is it running:", running() or "no")
    print("In front:", [line.strip() for line in adb("shell", "dumpsys", "activity", "activities").splitlines()
                        if "ResumedActivity" in line][:2])
    print("How it ended:", adb("shell", "dumpsys", "activity", "exit-info", "app.unstuck")[:2500])
    print("Crashes:", adb("logcat", "-d", "-b", "crash")[-5000:])
    print("Memory:", adb("shell", "cat", "/proc/meminfo")[:160])
    print("Last errors:", adb("logcat", "-d", "-s", "Unstuck:*", "chromium:*", "libc:F", "lowmemorykiller:*", "lmkd:*",
                              "ActivityManager:I")[-5000:])


def tap(text, wait=3, tries=20):
    for _ in range(tries):
        seen = places()
        # A new test phone is slow, so another app may hang, and Android's message about that covers ours
        if any("isn't responding" in place[0] and "Unstuck" not in place[0] for place in seen):
            _, x, y = next(place for place in seen if place[0] == "Wait")
            adb("shell", "input", "tap", str(x), str(y))
            time.sleep(3)
            continue
        match = next((place for place in seen if text.lower() in place[0].lower()), None)
        if match:
            adb("shell", "input", "tap", str(match[1]), str(match[2]))
            time.sleep(wait)
            return
        time.sleep(2)
    shot("not_found")
    why_closed()
    print("On the screen:", [place[0] for place in places()][:40])
    raise SystemExit(f"Could not find: {text}")


def open_page(name):
    """Everything is in the sidebar. A message that comes in may cover its button for a moment, so try again."""
    for _ in range(3):
        tap("Menu")
        if on_screen(name, tries=3):
            break
    tap(name)


def allow():
    """Clearing the app takes these away again. Installing it with -g gave them."""
    for what in ("RECORD_AUDIO", "READ_SMS", "POST_NOTIFICATIONS"):
        adb("shell", "pm", "grant", "app.unstuck", f"android.permission.{what}")


def use_it():
    """From the first start until it has read an SMS."""
    adb("shell", "am", "start", "-n", "app.unstuck/.MainActivity")
    tap("without a key", wait=8, tries=40)
    shot("1_first")
    first_run = running()
    tap("text box")
    adb("shell", "input", "text", "my%sgroup%sreport%sis%sdue%son%sFriday")
    tap("Send message", wait=6)
    shot("2_made")
    open_page("My day")
    shot("3_day")
    print("alarms:", adb("shell", "dumpsys", "alarm").count("app.unstuck/.Reminder"))
    for press in range(1, 3):  # the first Back may only close the keyboard
        adb("shell", "input", "keyevent", "4")
        time.sleep(4)
        assert in_front(), f"pressing Back {press} time(s) left the app instead of going to the first page"
        if on_screen("sorted?"):  # What do you need sorted?
            print("Back works, after pressing it", press, "time(s)")
            break
    adb("emu", "sms", "send", "CityPower", "Your bill of 840 rupees is due on 5 January 2027")
    adb("shell", "cmd", "notification", "allow_listener", "app.unstuck/app.unstuck.Listener")
    time.sleep(12)  # until the SMS no longer covers the top of the screen
    open_page("Catch me up")
    tap("phone's messages", wait=6)
    shot("4_messages")
    if not on_screen("City Power", tries=2):  # a slow phone can take a tap for a long press, so tap again
        tap("phone's messages", wait=6, tries=1)
    if not on_screen("City Power"):
        print("On the screen:", [place[0] for place in places()][:40])
        why_closed()
        raise SystemExit("The SMS was not found")
    assert running() == first_run, "the app closed and started again on the way"


try:
    print(adb("install", "-r", "-g", "Unstuck.apk"))
    adb("shell", "settings", "put", "global", "window_animation_scale", "0")
    time.sleep(45)  # Google's own services are still being set up, and stop once or twice
    for attempt in range(3):
        try:
            use_it()
            break
        except (SystemExit, AssertionError):
            # Only if Android itself says that a part of Google stopped, and took our app along. A mistake of ours still fails
            if attempt == 2 or not lost_a_part():
                raise
            print("Android stopped a part that the app needs, so starting over")
            adb("shell", "pm", "clear", "app.unstuck")
            allow()
            time.sleep(30)
    number, excuses = 0, 2
    while number < 3:  # once it closed right after it started, so start it a few times more
        adb("shell", "am", "force-stop", "app.unstuck")
        adb("shell", "am", "start", "-n", "app.unstuck/.MainActivity")
        time.sleep(25)
        if not in_front() and excuses and lost_a_part():
            # Android stops every app that uses a part of the system, such as WebView, when that part stops itself.
            # On this test phone that happens while Google's services are still being set up
            print("Android stopped a part that the app needs, so trying this start again")
            excuses -= 1
            continue
        number += 1
        if not running() or not on_screen("sorted?"):
            shot(f"5_start_{number}")
            print("On the screen:", [place[0] for place in places()][:40])
            why_closed()
            raise SystemExit(f"It did not stay open, start {number} of 3")
    shot("5_again")
    print("The app works on the phone")
finally:
    log = adb("logcat", "-d", "-s", "python.stdout:*", "python.stderr:*", "AndroidRuntime:E", "chromium:*")
    (SHOTS / "log.txt").write_text(log)
    print(log[-4000:])
    sys.stdout.flush()
