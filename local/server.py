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
from urllib.parse import parse_qs, urlsplit

HERE = Path(__file__).parent
APP = HERE if (HERE / "app.py").exists() else HERE.parent  # inside the phone app everything is in one folder
SECRET, NUMBER = secrets.token_urlsafe(32), secrets.token_urlsafe(16)
MOST = 30_000_000  # letters in one message. A file of 10 MB fits, and a trick to fill the memory doesn't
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
    global safe
    sys.path[:0] = [str(HERE), str(APP)]  # ours come before the real Streamlit
    import safe
    import streamlit
    session = streamlit.Session()
    os.environ["UNSTUCK_FOLDER"] = str(data_folder)  # store.py and budget.py keep everything there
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
    """Is it practice mode, and which keys are there? Older versions kept the keys in this file, so lock those."""
    try:
        saved = json.loads(settings.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        saved = {}  # not set up yet
    keys = {name: saved.pop(name) for name in safe.SECRETS if saved.get(name)}
    if keys:
        safe.save_keys(settings.parent, keys)
        settings.write_text(json.dumps(saved), encoding="utf-8")
    os.environ.update({name: str(value) for name, value in saved.items() if name == "MOCK"})
    safe.load_keys(settings.parent)


def is_ready():
    return os.environ.get("MOCK") == "1" or bool(os.environ.get("SARVAM_API_KEY"))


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
    timeout = 60  # seconds without a word from the other side

    def log_message(self, *_):
        pass

    def allowed(self):
        """Only our own page knows the secret. It comes in the address once, and then in a cookie. Another website
        may not use our cookie, and the Origin says who asks."""
        ours = f"127.0.0.1:{self.server.server_port}"
        if self.headers.get("Host") != ours or self.headers.get("Origin", f"http://{ours}") != f"http://{ours}":
            return False
        cookies = [part.strip().partition("=") for part in (self.headers.get("Cookie") or "").split(";")]
        given = [value for name, _, value in cookies if name == "unstuck"] + parse_qs(urlsplit(self.path).query).get("key", [])
        return any(secrets.compare_digest(one.encode(), SECRET.encode()) for one in given)

    def send(self, body, kind="application/json", status=200, to=None):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.safety()
        if to:
            self.send_header("Location", to)
        if status in (200, 303):  # never tell the secret to someone who didn't know it
            self.send_header("Set-Cookie", f"unstuck={SECRET}; HttpOnly; SameSite=Strict; Path=/")
        self.end_headers()
        self.wfile.write(body)

    def safety(self):
        """Rules for the page. Only our own scripts run, because each one has this number, and the page can't send
        anything to another address. So even if a trick got into the page, it could do nothing."""
        self.send_header("Content-Security-Policy", "default-src 'none'; connect-src 'self'; font-src 'self'; "
                         "style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; media-src 'self' blob: data:; "
                         f"script-src 'nonce-{NUMBER}' blob:; frame-src 'self'; base-uri 'none'; form-action 'none'; "
                         "frame-ancestors 'none'")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")

    def send_page(self, name):
        text = (HERE / name).read_text(encoding="utf-8")
        style = (APP / "style.css").read_text(encoding="utf-8")
        text = text.replace("<script", f'<script nonce="{NUMBER}"').replace("/*STYLE*/", style)
        text = text.replace("/*HAVE*/[]", json.dumps([one for one in safe.SECRETS if os.environ.get(one)]))  # only the names
        self.send(text.encode(), "text/html; charset=utf-8")

    def do_GET(self):
        if not self.allowed():
            return self.send(b"Open this from the Unstuck app.", "text/plain", 403)
        path = self.path.split("?")[0]
        if "?key=" in self.path:  # the secret is in the cookie now, so take it out of the address
            return self.send(b"", status=303, to="/")
        if path == "/":
            return self.send_page("page.html" if is_ready() else "setup.html")
        if path == "/setup":
            return self.send_page("setup.html")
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
            size = int(self.headers["Content-Length"] or 0)
            if not 0 <= size <= MOST:
                self.close_connection = True
                return self.send(b"", status=413)
            body = json.loads(self.rfile.read(size) or b"{}")
        except (ValueError, RecursionError):
            body = None
        if not isinstance(body, dict) or not isinstance(body.get("key", ""), str):
            return self.send(b"", status=400)
        if self.path == "/setup":
            return self.save_setup(body)
        # The answer comes in lines: first perhaps "thinking", and then the whole page
        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson")
        self.safety()
        self.end_headers()

        def tell(news):
            self.wfile.write(json.dumps(news).encode() + b"\n")
            self.wfile.flush()
        try:
            tell(run_app(body if "key" in body else None, self.headers, tell))
        except OSError:
            pass  # the window was closed

    def save_setup(self, body):
        """The key stays on this device, in the app's own folder, and safe.py locks it."""
        keys = {name: str(body[name]).strip() for name in safe.SECRETS if body.get(name)}
        forget = [name for name in body.get("forget", ()) if name in safe.SECRETS]
        safe.save_keys(Handler.data, keys, forget)
        for name in forget:
            os.environ.pop(name, None)
        if forget:
            return self.send(b"{}")
        saved = {"MOCK": "1" if body.get("practice") else "0"}
        self.settings.write_text(json.dumps(saved), encoding="utf-8")
        os.environ.update(saved | keys)
        for module in ("voice", "coach", "everyday", "fixer", "goals", "inbox", "about_you", "connect", "eyes", "reader", "subs", "apps"):
            if module in sys.modules:  # they looked at MOCK when they started
                sys.modules[module].MOCK = saved["MOCK"] == "1"
        self.send(b"{}")
