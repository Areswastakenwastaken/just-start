# Tells PyInstaller what goes into Unstuck.exe: all our files, and the packages that they use
from pathlib import Path
top = Path(SPECPATH).parent
ours = ["about_you", "budget", "coach", "connect", "everyday", "eyes", "fixer", "inbox", "phone", "reader", "rocket", "store", "talk", "voice"]
files = [(str(top / name), ".") for name in ("app.py", "style.css", "trip.html", "icon.png")]
files += [(str(top / "local" / name), ".") for name in ("page.html", "setup.html", "icons.woff2")]
files += [(str(font), "static") for font in (top / "static").glob("*.ttf")]
a = Analysis([str(top / "local" / "desktop.py")], pathex=[str(top / "local"), str(top)], datas=files,
             hiddenimports=[*ours, "streamlit", "sarvamai", "server", "dotenv", "dateutil.rrule", "PIL.Image", "PIL.ImageOps", "random", "concurrent.futures"],
             excludes=["pandas", "numpy", "pyarrow", "tkinter"])
exe = EXE(PYZ(a.pure), a.scripts, a.binaries, a.datas, name="Unstuck", console=False, icon=str(top / "icon.png"))
