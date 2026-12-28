"""The other apps we can look into: task apps, other mail, and Slack. Like connect.py, this can only read.

Every app here lets you make a key by yourself. Where the app can tell us what a key may do, we only accept keys that
can't change anything. Tasks are sorted here on your device, so Sarvam never sees them. Mail and Slack messages have
to be understood, so those do go to Sarvam."""
import os
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from html import unescape

import httpx

import connect
from connect import CannotConnect, message
from store import INDIA, now

MOST = 15  # tasks from each app


def ask(app, address, headers, method="GET", **more):
    """One question to an app. A problem never shows the key."""
    try:
        with httpx.Client(timeout=20, headers=headers) as web:
            answer = web.request(method, address, **more)
        if answer.status_code in (400, 401, 403):
            raise CannotConnect(f"{app} didn't accept the key. Make a new one, and save it with the gear.")
        answer.raise_for_status()
        return answer.json(), answer.headers
    except httpx.HTTPStatusError:
        raise CannotConnect(f"{app} is busy. Wait a minute, then try again.")
    except (httpx.HTTPError, ValueError):
        raise CannotConnect(f"I couldn't reach {app}. Check your internet, then try again.")


def task(what, place, link, day="", kind="issue"):
    """The same shape as in connect.read_github(). day is such as 2027-01-05, or 2027-01-05T18:30:00.000Z."""
    try:
        last = datetime.fromisoformat((day or "")[:19])
        if (day or "").endswith("Z"):  # that is London time, and in India it may be the next day already
            last += timedelta(hours=5, minutes=30)
    except ValueError:
        last = None
    if last and last.date() < now().date():
        last = None  # it is over already, so it says nothing about how urgent this is
    return " ".join(str(what).split())[:130], kind, place, link if str(link).startswith("https://") else "", last


def only_reads(app, allowed):
    if not allowed:
        raise CannotConnect(f"That {app} key can change things. Make one that can only read, and save it with the gear.")


def read_gitlab():
    key = {"PRIVATE-TOKEN": os.environ["GITLAB_TOKEN"]}
    address = "https://gitlab.com/api/v4"
    may = ask("GitLab", f"{address}/personal_access_tokens/self", key)[0]["scopes"]
    only_reads("GitLab", all(one.startswith("read_") for one in may))
    reviews = ask("GitLab", f"{address}/merge_requests", key,
                  params={"scope": "reviews_for_me", "state": "opened", "per_page": MOST})[0]
    issues = ask("GitLab", f"{address}/issues", key,
                 params={"scope": "assigned_to_me", "state": "opened", "per_page": MOST})[0]
    return ([task(f"Review: {one['title']}", one["references"]["full"], one["web_url"], kind="review") for one in reviews]
            + [task(f"Fix: {one['title']}", one["references"]["full"], one["web_url"], one.get("due_date")) for one in issues])


def read_trello():
    """Open cards that are yours, and cards on your boards that are due this month and belong to nobody."""
    key, token = os.environ["TRELLO_KEY"], os.environ["TRELLO_TOKEN"]
    headers = {"Authorization": f'OAuth oauth_consumer_key="{key}", oauth_token="{token}"'}
    address, fields = "https://api.trello.com/1", "name,due,dueComplete,shortUrl,idMembers"
    about = ask("Trello", f"{address}/tokens/{token}", headers)[0]
    only_reads("Trello", not any(one.get("write") for one in about["permissions"]))
    mine = ask("Trello", f"{address}/members/me/cards", headers, params={"filter": "visible", "fields": fields})[0]
    soon = ask("Trello", f"{address}/search", headers, params={
        "query": "is:open due:month", "modelTypes": "cards", "card_fields": fields, "cards_limit": 50})[0]["cards"]
    cards = {one["shortUrl"]: one for one in [*mine, *(one for one in soon if not one.get("idMembers"))]
             if not one.get("dueComplete")}
    found = [task(one["name"], "Trello", link, one.get("due")) for link, one in cards.items()]
    return sorted(found, key=lambda one: one[4] or datetime.max)[:MOST]


DONE = re.compile(r"done|complete|finished|closed|archived|cancel|published|submitted", re.I)


def read_notion():
    """Pages with a day that is still to come, or with a status that isn't done. Other pages are only notes."""
    found = ask("Notion", "https://api.notion.com/v1/search", {
        "Authorization": f"Bearer {os.environ['NOTION_TOKEN']}", "Notion-Version": "2022-06-28"}, "POST", json={
            "filter": {"property": "object", "value": "page"}, "page_size": 100,
            "sort": {"direction": "descending", "timestamp": "last_edited_time"}})[0]["results"]
    tasks = []
    for page in found:
        cells = list(page.get("properties", {}).values())
        title = "".join(part["plain_text"] for cell in cells if cell["type"] == "title" for part in cell["title"])
        days = [cell["date"]["start"] for cell in cells if cell["type"] == "date" and cell["date"]]
        states = [cell["status"]["name"] for cell in cells if cell["type"] == "status" and cell["status"]]
        ticked = any(cell["checkbox"] for cell in cells if cell["type"] == "checkbox")
        one = task(title, "Notion", page.get("url", ""), days[0] if days else "")
        if title and not ticked and not any(map(DONE.search, states)) and (one[4] or states) and not page.get("archived"):
            tasks.append(one)
    return sorted(tasks, key=lambda one: one[4] or datetime.max)[:MOST]


def read_linear():
    question = """{ viewer { assignedIssues(first: 15, filter: { state: { type: { nin: ["completed", "canceled"] } } }) {
        nodes { identifier title url dueDate } } } }"""
    answer = ask("Linear", "https://api.linear.app/graphql", {"Authorization": os.environ["LINEAR_KEY"]}, "POST",
                 json={"query": question})[0]
    if not answer.get("data"):
        raise CannotConnect("Linear didn't accept the key. Make a new one, and save it with the gear.")
    return [task(one["title"], f"Linear {one['identifier']}", one["url"], one["dueDate"])
            for one in answer["data"]["viewer"]["assignedIssues"]["nodes"]]


def read_slack():
    """Messages of the last days that were sent to you or that name you."""
    key = {"Authorization": f"Bearer {os.environ['SLACK_TOKEN']}"}

    def slack(what, **more):
        answer, about = ask("Slack", f"https://slack.com/api/{what}", key, params=more)
        if not answer.get("ok"):
            raise CannotConnect("Slack didn't accept the key. It needs the user permission search:read, and nothing else.")
        return answer, about
    me, about = slack("auth.test")
    may = [one.strip() for one in about.get("x-oauth-scopes", "").split(",") if one.strip()]
    only_reads("Slack", all(re.search(r":read\b|:history$|^identi", one) for one in may))
    since, found = f"{now() - timedelta(days=connect.DAYS_OF_MAIL + 1):%Y-%m-%d}", {}
    for wanted in ("to:me", f"<@{me['user_id']}>"):
        answer, _ = slack("search.messages", query=f"{wanted} after:{since}", count=20, sort="timestamp")
        found.update({one["permalink"]: one for one in answer["messages"]["matches"] if one.get("user") != me["user_id"]})
    messages = []
    for one in found.values():
        text = one["text"].replace(f"<@{me['user_id']}>", "you")
        text = re.sub(r"<(?:[^<>|]*\|)?([^<>|]*)>", r"\1", re.sub(r"<@\w+>", "someone", text))  # <link|its name>
        when = datetime.fromtimestamp(float(one["ts"]), INDIA).replace(tzinfo=None)
        messages.append(message(one.get("username") or "Someone", unescape(text)[:connect.LETTERS], when, "Slack"))
    return messages


# The mail service of an address, by the word after the @
SERVERS = {"gmail": "imap.gmail.com", "yahoo": "imap.mail.yahoo.com", "ymail": "imap.mail.yahoo.com",
           "rocketmail": "imap.mail.yahoo.com", "aol": "imap.aol.com", "icloud": "imap.mail.me.com",
           "me": "imap.mail.me.com", "mac": "imap.mail.me.com", "zoho": "imap.zoho.com", "zohomail": "imap.zoho.com",
           "fastmail": "imap.fastmail.com", "gmx": "imap.gmx.com", "yandex": "imap.yandex.com"}


def mail_name():
    return os.getenv("MAIL_ADDRESS", "").split("@")[-1].split(".")[0].capitalize() or "mail"


def other_mail(search, most, size):
    address = os.environ["MAIL_ADDRESS"].strip()
    service, _, country = address.lower().split("@")[-1].partition(".")
    if service in ("outlook", "hotmail", "live", "msn"):
        raise CannotConnect("Microsoft doesn't let small apps read Outlook mail. Let Outlook forward your mail to Gmail, "
                            "and connect that.")
    if service not in SERVERS:
        raise CannotConnect(f"I don't know the mail service {service}. Gmail, Yahoo, iCloud, Zoho, Fastmail, AOL, GMX and "
                            "Yandex work.")
    server = SERVERS[service].replace(".com", ".in") if service.startswith("zoho") and country == "in" else SERVERS[service]
    return connect.search_mail(mail_name(), server, address, os.environ["MAIL_APP_PASSWORD"], search, most, size)


def since(days):
    return "SINCE", f"{now() - timedelta(days=days):%d-%b-%Y}"


def read_mail():
    return other_mail(since(connect.DAYS_OF_MAIL), connect.MOST_MAIL, 60_000)


def read_receipts():
    *words, last = ("subscription", "renewal", "renewed", "receipt", "invoice", "membership", "autopay", "mandate", "premium")
    either = [part for word in words for part in ("OR", "SUBJECT", word)] + ["SUBJECT", last]
    return other_mail((*since(400), *either), 120, 25_000)


# What it is called, the keys it needs, and how to read it
TASKS = (("GitHub", ("GITHUB_TOKEN",), lambda: connect.read_github()), ("GitLab", ("GITLAB_TOKEN",), read_gitlab),
         ("Trello", ("TRELLO_KEY", "TRELLO_TOKEN"), read_trello), ("Notion", ("NOTION_TOKEN",), read_notion),
         ("Linear", ("LINEAR_KEY",), read_linear), ("calendar", ("CALENDAR_LINK",), lambda: connect.read_deadlines()))
MESSAGES = (("Gmail", ("GMAIL_ADDRESS", "GMAIL_APP_PASSWORD"), lambda: connect.read_gmail()),
            ("mail", ("MAIL_ADDRESS", "MAIL_APP_PASSWORD"), read_mail), ("Slack", ("SLACK_TOKEN",), read_slack))
RECEIPTS = (("Gmail", ("GMAIL_ADDRESS", "GMAIL_APP_PASSWORD"), lambda: connect.read_receipts()),
            ("mail", ("MAIL_ADDRESS", "MAIL_APP_PASSWORD"), read_receipts))


def connected(apps):
    """The apps that have their keys. In practice mode only the first one, with made-up things in it."""
    if connect.MOCK:
        return apps[:1]
    return [(mail_name() if name == "mail" else name, keys, read) for name, keys, read in apps if all(map(os.getenv, keys))]


def label(apps):
    """Such as "Gmail and Slack"."""
    *names, last = [name for name, _, _ in apps] or [""]
    return f"{', '.join(names)} and {last}" if names else last


def read_all(apps):
    """Look into all of them at the same time. One that doesn't work must not stop the others, so this returns what we
    found and what went wrong."""
    def look(app):
        try:
            return app[2](), ""
        except CannotConnect as problem:
            return problem.found, str(problem)
        except (KeyError, TypeError, IndexError, AttributeError):  # the app has changed how it answers
            return [], f"I couldn't understand what {app[0]} sent."
    with ThreadPoolExecutor(6) as pool:
        answers = list(pool.map(look, apps))
    problems = [problem for _, problem in answers if problem]
    if len(problems) == len(apps) and not any(found for found, _ in answers):
        raise CannotConnect(" ".join(problems))
    return [one for found, _ in answers for one in found], " ".join(problems)
