"""A small stand-in for Streamlit, so that app.py also runs on a phone and as a desktop app.

Streamlit itself is too big for a phone. This file knows only the commands that app.py uses. Each command
adds a piece to a tree, and page.html draws that tree with the same names, so style.css still fits."""
import base64
import functools
import hashlib
import threading
from types import SimpleNamespace

IN_AN_APP = True  # app.py asks this, because the real Streamlit doesn't have it

now = threading.local()  # what belongs to the run that is going on in this thread


class Rerun(BaseException):
    """Start app.py again from the top."""


class Stop(BaseException):
    """End this run."""


class SessionState(dict):
    """A dict that also works with dots: s.task is s["task"]."""
    def __getattr__(self, name):
        try:
            return self[name]
        except KeyError:
            raise AttributeError(f'st.session_state has no attribute "{name}"') from None

    __setattr__ = dict.__setitem__

    def __delattr__(self, name):
        try:
            del self[name]
        except KeyError:
            raise AttributeError(name) from None


class Session:
    """One open window: its state, what was typed, and the parts that refresh by themselves."""
    def __init__(self):
        self.state, self.widgets, self.media, self.fragments = SessionState(), {}, {}, {}
        self.toasts, self.callbacks, self.lock, self.stopped = [], {}, threading.Lock(), False


class Run:
    def __init__(self, session, event, headers, tell):
        self.session, self.event, self.headers, self.tell = session, event or {}, headers, tell
        self.root = {"t": "box", "kids": []}
        self.stack, self.used = [self.root], {}


def add(piece_type, /, **more):  # the / lets a piece have its own "kind", such as a warning
    if now.run.session.stopped:  # they did something else meanwhile
        raise Stop
    piece = {"t": piece_type, **{key: value for key, value in more.items() if value is not None}}
    now.run.stack[-1]["kids"].append(piece)
    return piece


def name(kind, label, key=None):
    """The same button has the same name each time, so that a click finds it again."""
    text = key or f"{kind}|{label}"
    now.run.used[text] = count = now.run.used.get(text, 0) + 1
    return text if count == 1 else f"{text}#{count}"


def happened(widget):
    """What they just did with this one, or None."""
    return now.run.event.get("value") if now.run.event.get("key") == widget else None


class Box:
    """A container. It works in a with block, and commands such as box.button() go inside it."""
    def __init__(self, piece):
        self.piece = piece

    def __enter__(self):
        now.run.stack.append(self.piece)
        return self

    def __exit__(self, *problem):
        now.run.stack.pop()

    def __getattr__(self, command):
        def inside(*args, **more):
            with self:
                return globals()[command](*args, **more)
        return inside


def container(key=None, **_):
    return Box(add("box", key=key, kids=[]))


def columns(parts, vertical_alignment="top", **_):
    widths = [1] * parts if isinstance(parts, int) else parts
    row = add("row", kids=[], center=vertical_alignment == "center")
    with Box(row):
        return [Box(add("column", width=width, kids=[])) for width in widths]


def popover(label, type="secondary", **_):
    return Box(add("popover", label=label, look=type, id=name("popover", label), kids=[]))


def html(body, unsafe_allow_javascript=False, **_):
    if hasattr(body, "read_text"):  # style.css is already in the page
        return
    add("html", html=body, scripts=unsafe_allow_javascript or None)


def button(label, key=None, type="secondary", icon=None, on_click=None, **_):
    widget = name("button", label, key)
    if on_click:
        now.run.session.callbacks[widget] = on_click
    add("button", id=widget, label=label, look=type, icon=icon)
    return happened(widget) is not None


def link_button(label, url, type="secondary", icon=None, **_):
    add("link", label=label, url=url, look=type, icon=icon)


def download_button(label, data, file_name=None, mime=None, type="secondary", icon=None, **_):
    data = data.encode() if isinstance(data, str) else data
    add("download", label=label, file=file_name, mime=mime, look=type, icon=icon, data=base64.b64encode(data).decode())


def as_file(sent):
    data = base64.b64decode(sent["data"])
    return SimpleNamespace(name=sent.get("name", "clip.wav"), getvalue=lambda: data)


def chat_input(hint="", key=None, accept_file=False, file_type=None, max_upload_size=10, **_):
    widget = name("chat", hint, key)
    add("chat", id=widget, hint=hint, files=[f".{kind}" for kind in file_type or []] if accept_file else None,
        most=max_upload_size)
    sent = happened(widget)
    if not sent:
        return None
    if not accept_file:
        return sent["text"]
    return SimpleNamespace(text=sent["text"], audio=None, files=[as_file(one) for one in sent.get("files", [])])


def text_area(label, value="", key=None, **_):
    # Without a key, a box with another text is another box
    widget = name("text", key or f"{label}{hashlib.md5(value.encode()).hexdigest()}", key)
    text = now.run.session.widgets.get(widget, value)
    add("text", id=widget, label=label, value=text)
    return text


def selectbox(label, options, key):
    state = now.run.session.state
    if state.get(key) not in options:
        state[key] = options[0]
    add("select", id=key, label=label, options=list(options), value=state[key])
    return state[key]


def audio_input(label, key=None, sample_rate=16000, **_):
    widget = name("audio", label, key)
    add("record", id=widget, label=label, rate=sample_rate)
    sent = happened(widget)
    return as_file(sent) if sent else None


def audio(data, autoplay=False, **_):
    number = hashlib.md5(data).hexdigest()
    now.run.session.media[number] = data
    add("sound", src=f"/media/{number}", autoplay=autoplay)


def metric(label, value, **_):
    add("metric", value=value)


def caption(text, **_):
    add("caption", text=text)


def iframe(page, height=None, **_):
    add("frame", html=page)


def message(kind):
    return lambda text, **_: add("alert", kind=kind, text=str(text))


warning, info, error = message("warning"), message("info"), message("error")


def toast(text, **_):
    now.run.session.toasts.append(text)


class spinner:
    """Tell the page at once that we are thinking, because the answer can take a while."""
    def __init__(self, text="", **_):
        self.text = text

    def __enter__(self):
        if now.run.session.stopped:
            raise Stop
        now.run.tell({"thinking": self.text, "long": now.run.stack[-1].get("key") == "long_wait"})  # see app.py

    def __exit__(self, *problem):
        pass


def rerun(**_):
    raise Rerun


def stop():
    raise Stop


def set_page_config(**_):
    pass


def fragment(function=None, run_every=None):
    """A part that runs again by itself, such as the timer."""
    if function is None:
        return lambda function: fragment(function, run_every)

    @functools.wraps(function)
    def show(*args, **more):
        number = function.__name__
        now.run.session.fragments[number] = lambda: function(*args, **more)
        with Box(add("fragment", id=number, every=run_every, kids=[])):
            return function(*args, **more)
    return show


def cache_data(function=None, **_):
    if function is None:
        return cache_data
    kept = {}

    @functools.wraps(function)
    def once(*args, **more):
        what = (args, tuple(sorted(more.items())))
        if what not in kept:
            kept[what] = function(*args, **more)
        return kept[what]
    return once


def component(title, html="", css="", js="", isolate_styles=True):
    """Our own JavaScript pieces, such as the star's button in talk.py."""
    def show(key=None, data=None, **callbacks):
        widget = name("component", title, key)
        add("component", id=widget, title=title, html=html, css=css, js=js, apart=isolate_styles, data=data)
        names = [callback[3:-7] for callback in callbacks]  # on_photo_change is about "photo"
        sent = happened(widget) or {}
        return SimpleNamespace(**{one: sent.get(one) for one in names})
    return show


class Context:
    ip_address = None  # this same device
    url = "http://localhost/"  # so store.py knows that this is their own device

    @property
    def headers(self):
        return now.run.headers


class State:
    """st.session_state always means the state of the window that is running now."""
    def __getattribute__(self, item):
        return getattr(now.run.session.state, item)

    def __setattr__(self, item, value):
        now.run.session.state[item] = value

    def __delattr__(self, item):
        delattr(now.run.session.state, item)

    def __getitem__(self, item):
        return now.run.session.state[item]

    def __setitem__(self, item, value):
        now.run.session.state[item] = value

    def __delitem__(self, item):
        del now.run.session.state[item]

    def __contains__(self, item):
        return item in now.run.session.state

    def __iter__(self):
        return iter(now.run.session.state)


session_state, context = State(), Context()
components = SimpleNamespace(v2=SimpleNamespace(component=component))
