"""Runs app.py on your own phone or computer, without Streamlit and without the internet site.

It is a tiny web server that only this device can reach. Every tap comes in as an event, app.py runs from
top to bottom, and page.html draws the result. A secret in the address keeps other apps out."""
import json
import os
import secrets
import sys
import threading
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).parent
APP = HERE if (HERE / "app.py").exists() else HERE.parent  # inside the phone app everything is in one folder
SECRET = secrets.token_urlsafe(24)
TYPES = {".html": "text/html", ".ttf": "font/ttf", ".woff2": "font/woff2", ".png": "image/png"}
PORT = 47113  # a number that no well-known program uses
session, code = None, None


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = os.name != "nt"  # on Windows, this would let two programs use the same port


def start(data_folder, port=PORT):
    """Start the server. data_folder is where the key, the history and the schedule are kept. The port stays the
    same if it can, because the page keeps choices such as Words for each address."""
    global session, code
    sys.path[:0] = [str(HERE), str(APP)]  # ours come before the real Streamlit
    import streamlit
    session = streamlit.Session()
    settings = Path(data_folder) / "settings.json"
    Handler.settings, Handler.data = settings, Path(data_folder)
    load_settings(settings)
    code = compile((APP / "app.py").read_text(encoding="utf-8"), "app.py", "exec")
    try:
        server = Server(("127.0.0.1", port), Handler)
    except OSError:  # something else has it, so take any free one
        server = Server(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_port}/?key={SECRET}"


def load_settings(settings):
    try:
        os.environ.update(json.loads(settings.read_text(encoding="utf-8")))
    except (OSError, ValueError):
        pass  # not set up yet


def is_ready():
    return os.environ.get("MOCK") == "1" or bool(os.environ.get("SARVAM_API_KEY"))


def use_folder(folder):
    """Keep what the app saves in the folder of the phone or desktop app, not next to the code."""
    import budget
    import store
    if store.FILE.parent != folder:
        store.FILE, budget.FILE = folder / "history.json", folder / "spending.json"


def run_app(event, headers, tell):
    """Run app.py until it is finished. st.rerun() starts it again, without the event."""
    import streamlit as st
    session.stopped = True  # if it is still busy with something older, that stops now
    with session.lock:
        session.stopped = False
        if event and event.get("kind") == "text":  # they changed a text
            session.widgets[event["key"]] = event["value"]
        elif event and event.get("kind") == "select":
            session.state[event["key"]] = event["value"]
        for key, value in (event or {}).get("texts", {}).items():  # what they typed just before the tap
            session.widgets[key] = value
        callback = event and session.callbacks.get(event.get("key"))
        session.callbacks = {}
        for turn in range(30):
            run = st.now.run = st.Run(session, event, headers, tell)
            try:
                if callback:
                    callback()
                    callback = None
                use_folder(Handler.data)
                if event and event.get("kind") == "fragment":
                    part = session.fragments.get(event["key"])
                    if part:
                        part()
                    return {"fragment": event["key"], "tree": run.root}
                exec(code, {"__name__": "__main__", "__file__": str(APP / "app.py")})
            except st.Rerun:
                event = None
                continue
            except st.Stop:
                if session.stopped:
                    return {"old": True}  # a newer event has taken over
            except Exception:
                traceback.print_exc()
                run.root["kids"].append({"t": "alert", "kind": "error",
                                         "text": "Something went wrong. Close the app and open it again."})
            toasts, session.toasts = session.toasts, []
            return {"tree": run.root, "toasts": toasts}
        raise RuntimeError("app.py kept starting again")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def allowed(self):
        """Only our own page knows the secret. It comes in the address once, and then in a cookie."""
        ours = self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"
        return ours and (f"key={SECRET}" in self.path or f"unstuck={SECRET}" in (self.headers.get("Cookie") or ""))

    def send(self, body, kind="application/json", status=200):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        if status == 200:  # never tell the secret to someone who didn't know it
            self.send_header("Set-Cookie", f"unstuck={SECRET}; HttpOnly; SameSite=Strict; Path=/")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if not self.allowed():
            return self.send(b"Open this from the Unstuck app.", "text/plain", 403)
        path = self.path.split("?")[0]
        if path == "/":
            page = "page.html" if is_ready() else "setup.html"
            text = (HERE / page).read_text(encoding="utf-8")
            style = (APP / "style.css").read_text(encoding="utf-8")
            return self.send(text.replace("/*STYLE*/", style).encode(), "text/html; charset=utf-8")
        if path == "/setup":
            return self.send((HERE / "setup.html").read_bytes(), "text/html; charset=utf-8")
        if path.startswith("/media/") and path[7:] in session.media:
            return self.send(session.media[path[7:]], "audio/wav")
        # Only these files, and never a path that someone made up
        files = {"/icons.woff2": HERE, "/app/static/Oxanium.ttf": APP / "static", "/icon.png": APP,
                 "/app/static/BrunoAce.ttf": APP / "static"}
        if path in files:
            file = files[path] / path.split("/")[-1]
            return self.send(file.read_bytes(), TYPES[file.suffix])
        self.send(b"", status=404)

    def do_POST(self):
        if not self.allowed():
            return self.send(b"", status=403)
        try:
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"] or 0)) or b"{}")
        except ValueError:
            body = None
        if not isinstance(body, dict) or not isinstance(body.get("key", ""), str):
            return self.send(b"", status=400)
        if self.path == "/setup":
            return self.save_setup(body)
        # The answer comes in lines: first perhaps "thinking", and then the whole page
        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson")
        self.end_headers()

        def tell(news):
            self.wfile.write(json.dumps(news).encode() + b"\n")
            self.wfile.flush()
        try:
            tell(run_app(body if "key" in body else None, self.headers, tell))
        except OSError:
            pass  # the window was closed

    def save_setup(self, body):
        """The key stays on this device, in the app's own folder."""
        names = ("SARVAM_API_KEY", "GMAIL_ADDRESS", "GMAIL_APP_PASSWORD", "CALENDAR_LINK")
        try:
            saved = json.loads(self.settings.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            saved = {}
        saved.update({name: str(body[name]).strip() for name in names if body.get(name)})
        saved["MOCK"] = "1" if body.get("practice") else "0"
        self.settings.write_text(json.dumps(saved), encoding="utf-8")
        os.environ.update(saved)
        for module in ("voice", "coach", "everyday", "fixer", "inbox", "about_you", "connect", "eyes", "reader"):
            if module in sys.modules:  # they looked at MOCK when they started
                sys.modules[module].MOCK = saved["MOCK"] == "1"
        self.send(b"{}")
