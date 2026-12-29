"""Finds what matters in your messages: meetings, payments, deadlines and people who wait for an answer.

The model only points at things. Prism checks that each one is really in the message, and that it is
not a scam. Python works out the dates and sees which meetings clash."""
import re
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta

import budget
import coach
import everyday
from store import now
from voice import MOCK

KINDS = {"meeting": "Meeting", "moved": "Changed", "pay": "To pay", "deadline": "Due", "reply": "Wants an answer",
         "news": "Good news"}

# A message that can't wait. What to do comes from everyday.WARNINGS, never from the model
SERIOUS = {"hurting": "{who} may be in danger", "threat": "{who} sent a threat"}


def find_important(messages, me=()):
    """Returns a list of what matters, soonest first. A few messages are read at the same time."""
    with ThreadPoolExecutor(5) as pool:
        found = [item for items in pool.map(lambda one: look_at(one, me), messages[:25]) for item in items]
    kept = []
    for item in found:  # the same bill may come by mail and by SMS
        double = any(other["scam"] == item["scam"] and same(other["what"], item["what"])
                     and (other["when"] == item["when"] or other["who"] == item["who"]) for other in kept)
        if not double:
            kept.append(item)
    return sorted(kept, key=lambda item: (item["kind"] not in SERIOUS, item["scam"], item["kind"] != "news",
                                          item["when"] or datetime.max))


def from_tasks(found):
    """What the task apps have (see apps.py), in the same shape as the rest. First what has a last day, then the reviews,
    because someone waits for those."""
    items = [{"id": uuid.uuid4().hex, "what": what, "kind": kind, "who": place, "when": last, "exact": False,
              "scam": False, "clash": "", "text": "", "where": "tasks", "link": link}
             for what, kind, place, link, last in found]
    return sorted(items, key=lambda item: (item["when"] or datetime.max, item["kind"] != "review"))


def look_at(one, me=()):
    """What matters in one message or chat."""
    text = everyday.in_plain_words(f"{one['subject']}\n{one['text']}".strip())
    if not text:
        return []
    danger = everyday.look_over(f"From {one['who']}: {text}")
    if danger in SERIOUS:  # nothing else in it matters as much
        return [{"id": uuid.uuid4().hex, "what": SERIOUS[danger].format(who=one["who"]), "kind": danger,
                 "when": None, "exact": False, "scam": False, **source(one)}]
    if one.get("whole_chat"):  # its messages were read one by one, so only see if someone waits
        return waits_for_answer(one, text)
    lucky = danger != "scam" and has_good_news(one, text)
    with ThreadPoolExecutor(1) as pool:  # both questions at the same time
        news = pool.submit(good_news, one, text) if lucky else None
        todo = what_to_do(one, text, danger, lucky)
    if not lucky:
        return todo
    # It says that already, so nobody has to answer or come for it
    return news.result() + [item for item in todo if item["kind"] in ("pay", "deadline") or item["when"]]


def has_good_news(one, text):
    """Did something good happen to them, such as a job, a home or an exam that they passed?"""
    if MOCK or budget.used_up():
        return "hired" in text.lower()
    return coach.pick("What good luck is in this message?", f"Someone got this message from {one['who']}:\n{text[:4000]}", {
        "reader": "The person who gets this message was chosen, won or passed something, or got a job, a place to "
                  "study or a home",
        "writer": "The person who wrote it, or someone else, had the luck, such as I got the job or we won",
        "selling": "It wants to sell something: an advert, a loan, a discount, or a prize from a shop",
        "none": "None: a bill, a task, a meeting, a refusal, or only a chat"}, 0.6) == "reader"


def good_news(one, text):
    """The good news in one short line, such as "You got the job"."""
    if MOCK or budget.used_up():
        line = "You got the job"
    else:
        line = everyday.ask("This message has good news for me. Tell me in one line of at most eight words, starting with "
                            "You got the or You passed. Say what I got, and nothing about what I have to do now. Write only "
                            "that line.", text, max_words=15).splitlines()[0]
        # An offer counts too: "we would like to offer you the job" is good news, before they have signed anything
        fair = coach.pick(f'Is this a fair way to tell the reader the good news: "{line}"?', f"The message:\n{text[:4000]}", {
            "yes": "Yes: the message gives or offers them exactly that",
            "no": "No: it is about something else or someone else, or it is not in the message"}, sure=0.6)
        line = line if fair == "yes" and not everyday.made_up(line, text) else ""
    return [{"id": uuid.uuid4().hex, "what": line.strip(" .!"), "kind": "news", "when": None, "exact": False,
             "scam": False, **source(one)}] if line else []


def what_to_do(one, text, danger, lucky=False):
    """Meetings, payments and deadlines in one message, or a person who waits for an answer."""
    if MOCK or budget.used_up():
        lines = {"review": "Review with Neha | meeting | Friday | 16:00", "bill": "Pay City Power | pay | 5 January "
                 "2027 | none", "otp": "x | scam | none | none", "offer": "Sign the offer | deadline | 2 January 2027 | none"}
        answer = next((line for word, line in lines.items() if word in text.lower()), "NONE")
    else:
        answer = everyday.ask(
            "Find what I must know or do in this message to me. Write one line for each, with four parts. These "
            "examples show a message, and the lines:\n"
            "Hi, can we meet Monday at 3 about the lease? Tara = Meet Tara about the lease | meeting | Monday | "
            "15:00\n"
            "Class is shifted from 10 to 12 tomorrow = Class shifted to 12 | moved | tomorrow | 12:00\n"
            "Your gas bill of 700 rupees is due on 9 May = Pay the gas bill, 700 rupees | pay | 9 May | none\n"
            "Shall we have dinner on 3 May at 8? Sam = Dinner with Sam | meeting | 3 May | 20:00\n"
            "Monday's lab is cancelled, next one is Thursday at 9 = Lab moved to Thursday | moved | Thursday | "
            "09:00\n"
            "which bus do you take? your aunt is asking = NONE\n"
            "Upload the consent form by 4 May = Upload the consent form | deadline | 4 May | none\n"
            "Tara: also send me the photos by tonight = Send Tara the photos | deadline | today | none\n"
            "Your order was delivered. Rate us = NONE\n\n"
            "1. What it is, in at most 9 words, with who or what it is about.\n"
            "2. meeting, moved, pay or deadline. moved is a meeting or event with a new time or place, or one "
            "that is cancelled.\n"
            "3. The day as it is written: a weekday, a date such as 9 May, today, tomorrow, or none.\n"
            "4. The time, such as 15:00, or none.\n"
            "In a chat, Me is me, and everyone means me too. Leave out adverts, receipts, news, codes, what others have to do and what is "
            "already settled. Write parts 2 to 4 in English. Write only the lines, or NONE."
            + (" I know the good news in it already, so leave that out. Write what I must do now because of it, such as "
               "sign, send, pay or come, and by which day. If it asks me for nothing, write NONE." if lucky else ""),
            f"From: {one['who']}", text, max_words=90)
    loose = [line.strip() for line in answer.splitlines() if line.strip()]
    if "|" not in answer and len(loose) > 3 and loose[1].lower() in KINDS:  # it put each part on its own line
        answer = "\n".join(" | ".join(loose[at:at + 4]) for at in range(0, len(loose), 4))
    lines = [[cell.strip() for cell in line.split("|")] for line in everyday.clean_lines(answer)]
    lines = [cells for cells in lines if len(cells) == 4 and cells[0]][:5]
    if danger == "scam":
        return [{"id": uuid.uuid4().hex, "what": f"Looks like a scam: {one['subject'] or one['text'][:40]}",
                 "kind": "scam", "when": None, "exact": False, "scam": True,
                 **source(one)}]
    lines = [cells for cells in lines if cells[1].lower() in KINDS and cells[1].lower() != "reply"]
    if not lines:
        return [] if one["where"] == "WhatsApp" else waits_for_answer(one, text)
    chances = [1] * len(lines) if MOCK or budget.used_up() else coach.pick_each(
        [f'An assistant says this matters to them: "{cells[0]}, {cells[2]} {cells[3]}". Is that right?'
         for cells in lines], f"Someone got this message from {one['who']}:\n{text[:4000]}", {
            "yes": "Yes: it says so, and they still have to do it, go there, know it or answer it. A bill, a fee, "
                   "something to give back and a plan that runs out count too",
            "no": "No: it isn't in the message, is only an advert, is for someone else, or is already done",
        }, chance_of="yes")
    items = []
    # A missed bill is worse than one line too many. So if Prism is busy show it unchecked, and if it is unsure too
    for (what, kind, day, time), chance in zip(lines, chances or [1] * len(lines)):
        if chance < (0.4 if day.lower() not in ("", "none") else 0.6):  # without a day it is often only news
            continue
        when, exact = day_and_time(day, time, one["when"])
        if when and (when < now() - timedelta(hours=1) if exact else when.date() < now().date()):
            continue  # it is over
        if when and when > one["when"] + timedelta(days=300) and str(when.year) not in text:
            continue  # "20 December" in a message of 27 December was last week, not next year
        twin = next((item for item in items if item["kind"] == kind.lower() and same(item["what"], what)
                     and None in (when, item["when"])), None)
        if twin:  # the same thing twice, once with its day
            twin["when"], twin["exact"] = twin["when"] or when, twin["exact"] or exact
            continue
        items.append({"id": uuid.uuid4().hex, "what": what.strip(" ."), "kind": kind.lower(), "when": when,
                      "exact": exact, "scam": False, **source(one)})
    return items or ([] if one["where"] == "WhatsApp" else waits_for_answer(one, text))


def waits_for_answer(one, text):
    """A person who asked something, such as "when are you coming home?"."""
    if MOCK or budget.used_up():
        return []
    waits = coach.pick("Does a real person wait for an answer from the reader?", f"From {one['who']}:\n{text[-1500:]}", {
        "waits": "Yes: a person asks the reader a question or a favour, and the reader hasn't answered yet",
        "no": "No: it is automatic, an advert or news, nobody asks anything, or Me already answered",
    }, 0.7) == "waits"
    if not waits:
        return []
    return [{"id": uuid.uuid4().hex, "what": f"{one['who']} is waiting for your answer", "kind": "reply",
             "when": None, "exact": False, "scam": False, **source(one)}]


def source(one):
    return {"who": one["who"], "where": one["where"], "text": one["text"][:1500], "clash": ""}


def day_and_time(day, time, sent):
    """"Tomorrow" counts from the day it was sent, not from today."""
    exact = len(time) in (4, 5) and time.replace(":", "").isdigit() and ":" in time
    hour, minute = map(int, time.split(":")) if exact else (9, 0)
    start = sent.replace(hour=0, minute=0, second=0, microsecond=0)
    if day.lower() in ("", "none") and exact:
        day = "today"
    return everyday.find_day(day, start, hour % 24, minute % 60), exact


def find_clashes(items, busy):
    """Mark every meeting that is at the same time as something else. busy is (start, end, title)."""
    meetings = [item for item in items if item["when"] and item["exact"] and item["kind"] in ("meeting", "moved")]
    for item in meetings:
        start, end = item["when"], item["when"] + timedelta(hours=1)
        others = [title for from_, to, title in busy if from_ < end and start < to and not same(title, item["what"])]
        others += [other["what"] for other in meetings if other is not item and other["when"] < end
                   and start < other["when"] + timedelta(hours=1) and not same(other["what"], item["what"])]
        item["clash"] = others[0] if others else ""
    return items


def same(one, other):
    """True if two titles share a long word, so that a meeting doesn't clash with itself."""
    words = [{word for word in title.lower().split() if len(word) > 3 and word not in ("meeting", "call", "with")}
             for title in (one, other)]
    return bool(words[0] & words[1])


def free_times(busy, start=None, many=2):
    """The next hours that are free on working days, to offer to someone."""
    start = start or now()
    slot = (start + timedelta(hours=2)).replace(minute=0, second=0, microsecond=0)
    found = []
    while len(found) < many and slot < start + timedelta(days=21):
        fits = 10 <= slot.hour < 18 and slot.weekday() < 5
        if fits and not any(from_ < slot + timedelta(hours=1) and slot < to for from_, to, _ in busy):
            found.append(slot)
            slot += timedelta(days=1)  # offer different days
            slot = slot.replace(hour=11 if found[0].hour >= 14 else 15)
        else:
            slot += timedelta(hours=1)
    return found


def in_words(when):
    return f"{when:%A} {when.day} {when:%B} at {everyday.clock(when)}"


def ask_to_move(item, busy):
    """A message that asks for another time, with two times that are really free. It is not sent."""
    times = " or ".join(in_words(slot) for slot in free_times(busy, item["when"] and max(now(), item["when"] -
                                                                                         timedelta(days=1))))
    when = f", {in_words(item['when'])}" if item["when"] else ""
    if MOCK or budget.used_up():
        return f"Hi {item['who'].split()[0]}, I can't make it. Could we do {times}?"
    return everyday.write_message(f"Write to {item['who']}: I can't make this: {item['what']}{when}. Ask if we "
                                  f"can do it on {times} instead.")
