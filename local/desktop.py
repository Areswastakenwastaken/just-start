"""Unstuck as a desktop app. Start it with: python local/desktop.py

It starts the small local server and shows its page in a window of our own. The window comes from pywebview
(pip install pywebview), and Windows draws the page in it with WebView2, which is a part of Windows 11. A computer
without these two opens the page in an Edge or Chrome window instead."""
import ctypes
import os
import shutil
import subprocess
import sys
import threading
import webbrowser
from pathlib import Path

if sys.stdout is None:  # the .exe has no terminal to print to
    sys.stdout = sys.stderr = open(os.devnull, "w")
HERE = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))  # inside the .exe, our files are somewhere else
sys.path.insert(0, str(HERE))
import server

BROWSERS = [
    r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe",
    r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe",
    r"%ProgramFiles%\Google\Chrome\Application\chrome.exe",
    r"%LocalAppData%\Google\Chrome\Application\chrome.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
]


def main():
    folder = Path(os.environ.get("UNSTUCK_FOLDER") or Path.home() / "Unstuck")  # history, schedule and key
    folder.mkdir(exist_ok=True)
    if os.environ.get("UNSTUCK_NO_WINDOW"):  # for tests
        Path(os.environ["UNSTUCK_NO_WINDOW"]).write_text(server.start(folder)[1])
        threading.Event().wait()
    bell = get_bell(folder)
    if bell is None:
        return  # it is open already, and that window comes to the front now
    address = server.start(folder)[1]
    if not own_window(address, folder, bell):
        browser_window(address, folder)


def get_bell(folder):
    """Unstuck is open only once, because two of them would mix up the saved files. So the first one hangs up a
    bell, and a second one rings it and stops. Returns the bell, or None if we rang it."""
    if os.name != "nt":
        return 0
    windows = ctypes.WinDLL("kernel32", use_last_error=True)
    windows.CreateEventW.restype = ctypes.c_void_p
    bell = windows.CreateEventW(None, False, False, "Unstuck " + str(folder).lower().replace("\\", "/"))
    if ctypes.get_last_error() != 183:  # 183 means that it was there before
        return bell
    ctypes.windll.user32.AllowSetForegroundWindow(-1)  # let the first one come to the front
    windows.SetEvent(ctypes.c_void_p(bell))
    return None


def wait_for_bell(window, bell):
    """Come to the front each time that someone starts Unstuck again."""
    screen = ctypes.windll.user32
    while ctypes.windll.kernel32.WaitForSingleObject(ctypes.c_void_p(bell), -1) == 0:
        if screen.IsIconic(window.native.Handle.ToInt32()):  # it was minimised
            screen.ShowWindow(window.native.Handle.ToInt32(), 9)
        screen.SetForegroundWindow(window.native.Handle.ToInt32())


def own_window(address, folder, bell):
    """Show the page in our own window until it is closed. Returns False if this computer can't do that."""
    try:
        import webview
        from webview.platforms import winforms
    except ImportError:  # not Windows, or pywebview is not installed
        return False
    if not winforms.is_chromium:  # an older Windows without WebView2
        return False
    webview.settings["ALLOW_DOWNLOADS"], webview.settings["ALLOW_FILE_URLS"] = True, False  # the calendar file
    flags = os.environ.get("WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS", "")  # and let the coach speak by itself:
    os.environ["WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS"] = f"{flags} --autoplay-policy=no-user-gesture-required"
    window = webview.create_window("Unstuck", address, width=1100, height=760, min_size=(400, 700),
                                   background_color="#04050A", text_select=True)
    window.events.before_show += lambda: like_an_app(window, address)
    window.events.shown += lambda: wait_for_bell(window, bell)
    window.events.closed += stop
    # Not private, so that it remembers choices such as Words
    webview.start(gui="edgechromium", private_mode=False, storage_path=str(folder / "webview"),
                  icon=str(HERE / "icon.ico"))
    stop()  # also if the window could not open


def stop():
    """End the program at once. The normal way takes two seconds, or longer if Sarvam is still answering, and if you
    opened Unstuck again in that time, nothing would happen. Every save is finished or not begun, so nothing breaks."""
    ctypes.windll.kernel32.TerminateProcess(ctypes.c_void_p(-1), 0)  # -1 means this program itself


def like_an_app(window, address):
    """What pywebview doesn't do by itself. It runs just before the window is shown."""
    from Microsoft.Web.WebView2.Core import CoreWebView2PermissionKind, CoreWebView2PermissionState

    # A dark title bar in the same colour as our page: 20 is dark, 35 the bar and 36 the words in it
    for part, colour in ((20, 1), (35, 0x0A0504), (36, 0xEEEBE6)):
        ctypes.windll.dwmapi.DwmSetWindowAttribute(window.native.Handle.ToInt32(), part,
                                                   ctypes.byref(ctypes.c_int(colour)), 4)

    def microphone(_, wanted):
        """Our own page may listen without asking each time. It only does so while the star is held."""
        ours = address.split("?")[0]
        listen = wanted.PermissionKind == CoreWebView2PermissionKind.Microphone and wanted.Uri.startswith(ours)
        # No camera, no place, no notifications: we never use those
        wanted.State = CoreWebView2PermissionState.Allow if listen else CoreWebView2PermissionState.Deny

    def only_ours(_, going):
        """This window never shows another website."""
        going.Cancel = not going.Uri.startswith((address.split("?")[0], "mailto:", "tel:", "data:text/calendar", "data:application/pdf"))

    def right_click(_, click):
        """Copy and paste where there is text, and nothing anywhere else."""
        click.Handled = not (click.ContextMenuTarget.IsEditable or click.ContextMenuTarget.HasSelection)

    def ready(_, start):
        if start.IsSuccess:
            page = window.native.webview.CoreWebView2
            page.PermissionRequested += microphone
            page.NavigationStarting += only_ours
            page.Settings.IsGeneralAutofillEnabled = page.Settings.IsPasswordAutosaveEnabled = False  # it keeps nothing
            page.Settings.AreDefaultContextMenusEnabled = True
            page.ContextMenuRequested += right_click

    window.native.webview.CoreWebView2InitializationCompleted += ready
    try:
        ring(window)
    except Exception as error:  # then the app still works, and says that a calendar is needed
        print("No notifications:", error)
        sys.modules["connect"].can_ring = False


def ring(window):
    """Watches the clock, and shows each reminder when it is due, also while the window is minimised."""
    from datetime import datetime
    from System.Windows.Forms import Timer
    import connect
    connect.can_ring = True
    timer, looked, shown = Timer(), [datetime.now()], []

    def look(*_):
        before, looked[0] = looked[0], datetime.now()
        due = [what for when, what in list(connect.to_ring) if before < when <= looked[0]]
        if due:
            shown[:] = [box for box in shown if not box.IsDisposed]
            shown.append(show_reminder(window, due, len(shown)))
    timer.Interval = 2000
    timer.Tick += look
    timer.Start()
    window.reminders = timer, shown  # or Python throws them away


def show_reminder(window, due, others=0):
    """A small window of our own, on top of everything, that stays until they close it. Windows' own notifications are
    silent and gone after a few seconds, so people missed them. It has no real buttons: if they are typing just then,
    a key can't press one by accident."""
    import winsound
    from System.Drawing import Color, Font, Point, Size
    from System.Windows.Forms import Cursors, Form, FormBorderStyle, FormStartPosition, Label, Screen
    windows = ctypes.windll.user32
    was_in_front, handle = windows.GetForegroundWindow(), window.native.Handle.ToInt32()
    box = Form()
    big = box.DeviceDpi / 96  # a screen set to 150% needs a bigger window
    place = lambda *numbers: [int(number * big) for number in numbers]
    box.Text, box.TopMost, box.ShowInTaskbar = "Unstuck reminder", True, False
    box.FormBorderStyle, box.StartPosition = getattr(FormBorderStyle, "None"), FormStartPosition.Manual
    box.BackColor, box.Size = Color.FromArgb(22, 28, 44), Size(*place(380, 132))
    area = Screen.PrimaryScreen.WorkingArea
    box.Location = Point(area.Right - box.Width - 20, area.Bottom - (box.Height + 12) * (others % 5 + 1) - 8)  # above the ones that are still open

    def words(text, size, colour, x, y, wide, high, click=None):
        label = Label()
        label.Text, label.Font, label.ForeColor = text, Font("Segoe UI", size), Color.FromArgb(*colour)
        label.Location, label.Size, label.AutoEllipsis = Point(*place(x, y)), Size(*place(wide, high)), True
        label.UseMnemonic = False  # or an & in their words disappears
        if click:
            label.Cursor = Cursors.Hand
            label.Click += click
        box.Controls.Add(label)

    def open_unstuck(*_):
        box.Close()
        if windows.IsIconic(handle):
            windows.ShowWindow(handle, 9)
        windows.SetForegroundWindow(handle)
    words("It's time", 9.0, (160, 172, 200), 18, 12, 340, 20)
    words(", ".join(due), 13.0, (255, 255, 255), 16, 34, 350, 54)
    words("Open Unstuck", 10.0, (150, 190, 255), 16, 98, 120, 24, open_unstuck)
    words("Close", 10.0, (200, 206, 220), 312, 98, 54, 24, lambda *_: box.Close())
    box.Show()
    if was_in_front:
        windows.SetForegroundWindow(was_in_front)  # they go on typing where they were
    windows.FlashWindow(handle, True)  # our button in the taskbar lights up too
    winsound.PlaySound("Notification.Reminder", winsound.SND_ALIAS | winsound.SND_ASYNC)
    return box


def browser_window(address, folder):
    """Without WebView2: a window of Edge or Chrome, without an address bar."""
    found = [path for path in map(os.path.expandvars, BROWSERS) if Path(path).exists()]
    browser = found[0] if found else shutil.which("google-chrome") or shutil.which("chromium")
    if browser:
        # Its own profile, so that the program waits here until the window is closed. No extensions, because Edge
        # copies them into it, and then they open their own welcome pages
        subprocess.run([browser, f"--app={address}", f"--user-data-dir={folder / 'window'}", "--window-size=1100,760",
                        "--no-first-run", "--disable-extensions", "--disable-sync", "--autoplay-policy=no-user-gesture-required"])
    else:
        webbrowser.open(address)
        input("Unstuck is open in your browser. Press Enter here to close it.")


if __name__ == "__main__":
    main()
