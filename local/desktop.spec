# Tells PyInstaller what goes into Unstuck.exe: all our files, and the packages that they use.
#     pyinstaller local/desktop.spec
# It makes a folder with the program in it, which starts fast. local/install.ps1 puts that folder in its place.
# With ONE_FILE=1 it makes one file instead, which is easier to download but starts a bit slower.
import os
from pathlib import Path
from PyInstaller.utils.win32.versioninfo import (FixedFileInfo, StringFileInfo, StringStruct, StringTable, VarFileInfo,
                                                 VarStruct, VSVersionInfo)

top = Path(SPECPATH).parent
one_file = os.environ.get("ONE_FILE") == "1"
ours = ["about_you", "alarm", "apps", "budget", "coach", "connect", "everyday", "eyes", "fixer", "goals", "inbox", "pdf", "phone", "reader", "rocket", "safe", "store", "subs", "talk", "voice"]
files = [(str(top / name), ".") for name in ("app.py", "style.css", "trip.html", "icon.png")]
files += [(str(top / "local" / name), ".") for name in ("page.html", "setup.html", "icons.woff2", "icon.ico")]
files += [(str(font), "static") for font in (top / "static").glob("*.ttf")]
a = Analysis([str(top / "local" / "desktop.py")], pathex=[str(top / "local"), str(top)], datas=files,
             hookspath=[str(top / "local" / "hooks")],
             hiddenimports=[*ours, "streamlit", "sarvamai", "server", "dotenv", "dateutil.rrule", "dateutil.tz", "PIL.Image", "PIL.ImageOps", "random", "concurrent.futures"],
             excludes=["pandas", "numpy", "pyarrow", "tkinter"])
# The name that Windows shows in the Task Manager and in the file's properties
about = VSVersionInfo(ffi=FixedFileInfo(filevers=(1, 0, 0, 0), prodvers=(1, 0, 0, 0)), kids=[
    StringFileInfo([StringTable("040904B0", [StringStruct("FileDescription", "Unstuck"), StringStruct("ProductName", "Unstuck"),
                                             StringStruct("FileVersion", "1.0"), StringStruct("ProductVersion", "1.0")])]),
    VarFileInfo([VarStruct("Translation", [1033, 1200])])])
exe = EXE(PYZ(a.pure), a.scripts, *([a.binaries, a.datas] if one_file else []), exclude_binaries=not one_file,
          name="Unstuck", console=False, upx=False, icon=str(top / "local" / "icon.ico"), version=about)
if not one_file:
    COLLECT(exe, a.binaries, a.datas, name="Unstuck", upx=False)
