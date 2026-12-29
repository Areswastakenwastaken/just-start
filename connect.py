"""Reads your mail, calendar, documents and chats. It can only read: nothing here can send, change or
delete anything.

Gmail and the calendar need two secrets in .env, so they only work on your own computer. No website
may read WhatsApp or SMS, so those come in as an exported chat, a screenshot or pasted text."""
import email
import email.policy
import imaplib
import io
import os
import re
import ssl
from datetime import datetime, timedelta, timezone
from html import unescape

import httpx  # comes with sarvamai
from dateutil.rrule import rrulestr  # comes with Streamlit
from dateutil.tz import tzical

from store import INDIA, now
from voice import MOCK

try:
    import phone_access  # only inside the Android app
except ImportError:
    phone_access = None

DAYS_OF_MAIL, MOST_MAIL, LETTERS = 3, 25, 1500
DAYS_AHEAD = 14


class CannotConnect(Exception):
    """The message is shown to the user, so keep it simple. found is what we could read all the same."""
    def __init__(self, text, found=()):
        super().__init__(text)
        self.found = list(found)


def has_phone():
    return phone_access is not None


def read_phone(days=DAYS_OF_MAIL, most=40):
    """SMS and WhatsApp notifications of the last days, in the Android app. The phone asks first."""
    found = [message(one["who"], one["text"], datetime.fromtimestamp(one["when"] / 1000, INDIA).replace(tzinfo=None),
                     one["where"]) for one in phone_access.messages(days, most)]
    if not found:
        raise CannotConnect("I found no messages. Allow SMS, and switch Unstuck on under notification access. "
                            "WhatsApp messages count from then on.")
    return sorted(found, key=lambda one: one["when"], reverse=True)


to_ring = []  # (when, what) for the Windows app, see ring() in local/desktop.py
can_ring = False  # True in the Windows app


def set_reminders(schedule):
    """In the Android app every part of the schedule becomes a real reminder on the phone. The Windows app shows them
    while it is open."""
    to_ring[:] = [(datetime.fromisoformat(part["start"]).replace(tzinfo=None), part["what"]) for part in schedule]
    if phone_access:
        phone_access.remind([(int(datetime.fromisoformat(part["start"]).replace(tzinfo=INDIA).timestamp() * 1000),
                              part["what"]) for part in schedule[:60]])


def has_calendar():
    return MOCK or bool(os.getenv("CALENDAR_LINK"))


def message(who, text, when, where, subject=""):
    return {"who": who, "text": text, "when": when, "where": where, "subject": subject}


def read_gmail():
    """The last few days of the inbox, without adverts."""
    if MOCK:
        return [message("Neha Rao", "Can we move our review to Friday at 4 pm? Neha", now(), "Gmail", "Review"),
                message("City Power", "Your bill of 1,846 rupees is due on 5 January 2027.", now(), "Gmail", "Bill")]
    return search_gmail(f"newer_than:{DAYS_OF_MAIL}d -category:promotions -category:social", MOST_MAIL, 60_000)


def read_receipts():
    """Mails of the last 13 months about subscriptions, for subs.py. That is long enough for a yearly one."""
    if MOCK:
        return [message("Spotify", "Your Premium plan was renewed. You paid 119 rupees.", now(), "Gmail", "Receipt")]
    return search_gmail("newer_than:400d {subject:(subscription) subject:(renewal) subject:(renewed) subject:(receipt) "
                        "subject:(invoice) subject:(membership) subject:(autopay) subject:(mandate) subject:(premium)} "
                        "-category:social", 120, 25_000)


def search_gmail(wanted, most, size):
    return search_mail("Gmail", "imap.gmail.com", os.environ["GMAIL_ADDRESS"], os.environ["GMAIL_APP_PASSWORD"],
                       ("X-GM-RAW", f'"{wanted}"'), most, size)


def search_mail(name, server, address, password, search, most, size):
    """The newest mails that fit. The inbox is opened read-only, and mails stay unread. size is how much of each to read."""
    real_server = ssl.create_default_context()  # without this, Python doesn't check who answers
    try:
        with imaplib.IMAP4_SSL(server, 993, timeout=20, ssl_context=real_server) as box:
            box.login(address, password.replace(" ", ""))
            box.select("INBOX", readonly=True)
            _, found = box.uid("SEARCH", *search)
            numbers, mails = found[0].split()[-most:], []
            for at in range(0, len(numbers), 20):  # some at a time is much quicker than one by one
                _, parts = box.uid("FETCH", b",".join(numbers[at:at + 20]), f"(BODY.PEEK[]<0.{size}>)")  # PEEK leaves it unread
                mails += [read_mail(part[1], name) for part in parts if isinstance(part, tuple)]
            return mails[::-1]
    except imaplib.IMAP4.error:
        raise CannotConnect(f"{name} didn't accept the address or the app password. Check them with the gear, then try again.")
    except OSError:
        raise CannotConnect(f"I couldn't reach {name}. Check your internet, then try again.")


def read_mail(raw, where="Gmail"):
    """One raw mail as who, subject, when and plain text."""
    mail = email.message_from_bytes(raw, policy=email.policy.default)
    body = mail.get_body(("plain", "html"))
    try:
        text = body.get_content() if body else ""
    except (LookupError, ValueError):  # a strange or cut-off encoding
        text = ""
    if body and body.get_content_subtype() == "html":
        text = unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?is)<(style|script).*?</\1>", " ", text)))
    text = re.split(r"\n\s*(?:On .{5,120} wrote:|-----Original Message)", text)[0]  # only the new part
    try:
        when = mail["date"].datetime
        when = when.astimezone(INDIA).replace(tzinfo=None) if when.tzinfo else when
    except (AttributeError, TypeError, ValueError, OverflowError):
        when = now()
    who = re.sub(r"\s*<.*?>|\"", "", str(mail["from"] or "Someone")).strip() or "Someone"
    return message(who, " ".join(text.split())[:LETTERS], when, where, str(mail["subject"] or ""))


# What waits for you on GitHub: the search, what it is, and what we call it
WAITING = (("is:pr review-requested:{me}", "review", "Review"), ("is:issue assignee:{me}", "issue", "Fix"),
           ("is:pr author:{me} review:changes_requested", "issue", "Change your code"))


def read_github():
    """Issues and reviews that wait for you, as (what, kind, repository, link, last day or None). GitHub sorts them for
    us already, so none of this goes to Sarvam."""
    if MOCK:
        return [("Review: Fix the login page", "review", "neha/shop #7", "https://github.com/neha/shop/pull/7", None),
                ("Fix: The menu is too small", "issue", "neha/shop #4", "https://github.com/neha/shop/issues/4",
                 now() + timedelta(days=3))]
    token = os.environ["GITHUB_TOKEN"].strip()
    if not token.startswith("github_pat_"):  # the older kind can nearly always change and delete things
        raise CannotConnect("That is the older kind of GitHub token, which can change things. Make a fine-grained one "
                            "that can only read.")
    try:
        with httpx.Client(base_url="https://api.github.com", timeout=20, headers={
                "Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}) as github:
            answer = github.get("/user")
            answer.raise_for_status()
            me, found = answer.json()["login"], {}
            for search, kind, name in WAITING:
                answer = github.get("/search/issues", params={
                    "q": f"is:open archived:false {search.format(me=me)}", "sort": "updated", "per_page": 15})
                answer.raise_for_status()
                for one in answer.json()["items"]:
                    found.setdefault(one["html_url"], read_issue(one, kind, name))
            return list(found.values())
    except httpx.HTTPStatusError as problem:
        if problem.response.status_code == 401:
            raise CannotConnect("GitHub didn't accept the token. It may be too old. Make a new one, and save it with the gear.")
        raise CannotConnect("GitHub is busy, or the token may not read this. Wait a minute, then try again.")
    except (httpx.HTTPError, ValueError, KeyError):
        raise CannotConnect("I couldn't reach GitHub. Check your internet, then try again.")


def read_issue(one, kind, name):
    link = one["html_url"] if one["html_url"].startswith("https://github.com/") else "https://github.com/"
    place = "/".join(one["repository_url"].split("/")[-2:])
    due = (one.get("milestone") or {}).get("due_on")  # such as 2027-01-05T08:00:00Z
    last = datetime.strptime(due[:10], "%Y-%m-%d") if due else None
    if last and last.date() < now().date():
        last = None  # it is over already, so it says nothing about how urgent this is
    return f"{name}: {' '.join(one['title'].split())[:120]}", kind, f"{place} #{one['number']}", link, last


def read_calendar():
    """What is in their calendars in the next two weeks: a list of (start, end, title)."""
    if MOCK:
        day = now().replace(hour=16, minute=0, second=0, microsecond=0) + timedelta(days=1)
        return [(day, day + timedelta(hours=1), "Dentist")]
    return sorted(from_calendars(read_events))


def read_deadlines():
    """What is due: assignments from Moodle and Canvas, or tasks from Todoist. The same shape as in read_github()."""
    return sorted(from_calendars(find_deadlines), key=lambda one: one[4])


def from_calendars(read):
    """Open every private calendar link that they gave us. Google, Outlook, iCloud, Moodle, Canvas and Todoist have one."""
    found, problems = [], []
    for link in os.environ["CALENDAR_LINK"].split():
        link = re.sub("^webcal://", "https://", link)
        name = httpx.URL(link).host if link.startswith("https://") else "calendar"  # never show the link: it is a secret
        try:
            if not link.startswith("https://"):
                raise ValueError  # anyone in between could read it
            answer = httpx.get(link, timeout=20, follow_redirects=True)
            answer.raise_for_status()
            if "BEGIN:VCALENDAR" not in answer.text[:500] or answer.url.scheme != "https":
                raise ValueError
            found += read(answer.text)
        except (httpx.HTTPError, ValueError):
            problems.append(f"I couldn't open your {name} link. Copy the private iCal address again, and save it with the gear.")
    if problems:
        raise CannotConnect(" ".join(problems), found)
    return found


def split_events(text):
    """Every event in a calendar file, with its lines by name. Long lines are folded: the rest starts with a space on the
    next line."""
    text = re.sub(r"\r?\n[ \t]", "", text)
    zones = read_zones(text)
    for block in text.split("BEGIN:VEVENT")[1:]:
        lines = [line for line in block.split("END:VEVENT")[0].splitlines() if ":" in line]
        field = {re.split("[;:]", line)[0]: line for line in lines}
        try:
            start = read_time(field["DTSTART"], zones)
            end = read_time(field["DTEND"], zones) if "DTEND" in field else None
        except (KeyError, ValueError):
            continue
        if not re.search(r"(?m)^STATUS:CANCELLED", block):
            yield field, lines, start, end, zones


def words_of(field, name, empty=""):
    text = field.get(name, f":{empty}").split(":", 1)[1]
    return re.sub(r"\\(.)", lambda found: " " if found[1] in "nN" else found[1], text).strip()


def read_events(text, today=None):
    """What fills their time: (start, end, title)."""
    today = today or now()
    last, events = today + timedelta(days=DAYS_AHEAD), []
    for field, lines, start, end, zones in split_events(text):
        end = end or start + timedelta(hours=1)
        if "VALUE=DATE:" in field["DTSTART"] or end <= start:
            continue  # a birthday, a holiday or a deadline fills no time
        starts = [start]
        if "RRULE" in field and not re.search("FREQ=(SECOND|MINUTE)LY", field["RRULE"]):  # those never end
            rule = re.sub(r"UNTIL=(\d{8})\w*", r"UNTIL=\1T235959", field["RRULE"].split(":", 1)[1])
            try:
                starts = rrulestr(rule, dtstart=start).between(today - timedelta(days=1), last)
            except ValueError:
                pass
        skipped = {read_time(line.split(":")[0] + ":" + when, zones) for line in lines if line.startswith("EXDATE")
                   for when in line.split(":", 1)[1].split(",") if re.fullmatch(r"\d{8}T\d{6}Z?", when)}
        events += [(when, when + (end - start), words_of(field, "SUMMARY", "Busy")) for when in starts
                   if when not in skipped and when + (end - start) > today and when < last]
    return sorted(events)


DUE = re.compile(r"\b(due|deadline|submit|submission|assignment|homework|closes|hand in)\b", re.I)


def find_deadlines(text, today=None):
    """Something that is due has no length, or takes the whole day. Holidays do too, so the words or the app must fit."""
    today = today or now()
    todoist, found = "todoist" in text[:1000].lower(), []
    for field, _, start, end, _ in split_events(text):
        title, whole_day = words_of(field, "SUMMARY"), "VALUE=DATE:" in field["DTSTART"]
        no_length = whole_day or not end or end <= start
        if (no_length and title and (todoist or DUE.search(title) or "assignment" in field.get("UID", ""))
                and today.date() <= start.date() <= (today + timedelta(days=30)).date()):
            link = words_of(field, "URL")
            found.append((" ".join(title.split())[:130], "issue", "Todoist" if todoist else "From your calendar",
                          link if link.startswith("https://") else "", start))
    return found


def read_zones(text):
    """The time zones that a calendar file explains, by name. Outlook has its own names for them."""
    zones = {}
    for block in re.findall(r"(?s)BEGIN:VTIMEZONE.*?END:VTIMEZONE", text):
        try:
            found = tzical(io.StringIO(block.replace("\r", "") + "\n"))
            zones.update({name: found.get(name) for name in found.keys()})
        except (ValueError, IndexError, KeyError):
            pass  # then we take it as Indian time
    return zones


def read_time(line, zones=None):
    """DTSTART;TZID=Asia/Kolkata:20270105T160000 or one that ends in Z, which is London time."""
    name, text = line.split(":", 1) if line.count(":") == 1 else line.rsplit(":", 1)
    text = text.strip()
    if text.endswith("Z"):
        moment = datetime.strptime(text, "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
        return moment.astimezone(INDIA).replace(tzinfo=None)
    moment = datetime.strptime(text, "%Y%m%dT%H%M%S" if "T" in text else "%Y%m%d")
    zone = re.search(r'TZID="?([^;"]+)', name)
    if zone and (zones or {}).get(zone[1]):
        moment = moment.replace(tzinfo=zones[zone[1]]).astimezone(INDIA).replace(tzinfo=None)
    return moment


DOC = re.compile(r"https://docs\.google\.com/document/d/([\w-]{20,})\S*")


def open_docs(text):
    """Replace a Google Docs link with what the document says. Only works if it is shared by link."""
    found = DOC.search(text)
    if not found or MOCK:
        return text
    try:
        answer = httpx.get(f"https://docs.google.com/document/d/{found[1]}/export?format=txt", timeout=20,
                           follow_redirects=True)
    except httpx.HTTPError:
        raise CannotConnect("I couldn't reach Google Docs. Check your internet, then try again.")
    if answer.status_code != 200 or "text/plain" not in answer.headers.get("content-type", ""):
        raise CannotConnect("I can't open that document. In Google Docs, press Share and choose \"Anyone with "
                            "the link\", or download it and send me the file.")
    return f"{text.replace(found[0], '').strip()}\n\n{answer.content.decode('utf-8-sig')[:20_000]}".strip()


# 27/12/26, 4:10 pm - Neha: hello        and on an iPhone: [27/12/26, 4:10:05 PM] Neha: hello
CHAT = re.compile(r"^\W*(\d{1,2})[/.](\d{1,2})[/.](\d{2,4}),?\s+(\d{1,2}):(\d\d)(?::\d\d)?\s*([ap]\.?m\.?)?\]?\s*"
                  r"(?:-\s*)?([^:]{1,40}): (.*)$", re.I)


# Words that go with a day or a time, in English and Hinglish
WHEN = re.compile(r"\d|today|tonight|tomorrow|day\b|week|month|morning|evening|night|soon|due|deadline|\baaj\b|\bkal\b|parso|"
                  r"subah|shaam|raat|आज|कल|परसों", re.I)


def read_chat(text):
    """An exported WhatsApp chat, or anything else that was pasted, such as an SMS."""
    messages = []
    for line in text.replace("\u202f", " ").replace("\u200e", "").splitlines():
        found = CHAT.match(line)
        if found:
            day, month, year, hour, minute, half, who, words = found.groups()
            hour = int(hour) % 12 + (12 if half.lower().startswith("p") else 0) if half else int(hour)
            try:
                when = datetime(int(year) % 100 + 2000, int(month), int(day), hour, int(minute))
            except ValueError:
                continue
            messages.append(message(who.strip(), words, when, "WhatsApp"))
        elif messages:
            messages[-1]["text"] += "\n" + line  # the same message goes on
    if not messages:
        return [message("Someone", text.strip()[:4000], now(), "Message")]
    recent = [one for one in messages if one["when"] > messages[-1]["when"] - timedelta(days=DAYS_OF_MAIL)][-80:]
    talk = "\n".join(f"{one['who']}: {one['text']}" for one in recent)[-4000:]
    # A busy chat is too much for one question, so read the messages that name a time one by one
    timed = [one for one in recent if WHEN.search(one["text"]) and one["who"] not in ("Me", "You")][-20:]
    others = [one["who"] for one in recent if one["who"] not in ("Me", "You")] or ["Someone"]
    return [*timed, {**message(others[-1], talk, recent[-1]["when"], "WhatsApp"),
                     "whole_chat": True}]
