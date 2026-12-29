"""You tell it a problem, and it gets to work: it splits the problem up, does the first part itself,
and fits the rest into your days. It never tells you how to do something that it can do for you.

The model only says what the parts are and when they are due. Python makes the schedule, because the
model is bad at dates and would put two things at the same time."""
import re
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from difflib import get_close_matches

import budget
import coach
import everyday
import subs
from store import now
from voice import MOCK

# What each part can be. The first three are things that we can make for them
KINDS = ("message", "call", "make", "do", "fixed")  # fixed is an appointment
DAY_STARTS, DAY_ENDS = 9, 21   # hours, unless they say when they are free
OPEN = (10, 18)                # when offices, doctors and shops pick up the phone, and not on Sundays
BREAK = timedelta(minutes=15)  # between two things
FIELDS = {"id", "what", "kind", "minutes", "start", "by", "exact", "late", "moved", "starter", "about"}
MOST_A_DAY = 4                 # more only if it would be late otherwise


def split_up(problem, reference="", before="", hours=""):
    """Returns (parts, free hours, busy days). Each part is a dict with what, kind, minutes, day, time.
    Small questions at the same time are quicker than one big one, and more often right.
    hours is what they once told us about when they are free. It counts if they don't say it now."""
    if budget.used_up() and not MOCK:  # no real replies until midnight, so keep their own words and invent nothing
        return [{"what": " ".join(problem.split())[:80], "about": problem, "kind": "do", "minutes": 25, "day": "none",
                 "time": "none"}], (DAY_STARTS, DAY_ENDS), []
    if MOCK:
        return read_parts("Write the outline | make | 15 | Friday\nFill in the first half | make | 45 | Friday\n"
                          "Tell the group it is coming | message | 5 | none"), (DAY_STARTS, DAY_ENDS), []
    with ThreadPoolExecutor() as pool:
        times = pool.submit(everyday.ask, TIMES, problem, "", "", 80)
        problems = pool.submit(if_possible, everyday.ask, PROBLEMS, problem, "", "", 120)
        # Two quick drafts of the whole plan, and then Prism picks the better one
        second = None if before else pool.submit(if_possible, split_one, problem, reference, before)
        drafts = [split_one(problem, reference, before), second and second.result()]
        parts = best_of([draft for draft in drafts if draft], problem)
        things = [thing for thing in everyday.clean_lines(problems.result() or "")
                  if not from_example(thing, problem) and not ONLY_A_HABIT.search(thing)][:6]
        if len(things) > 1 and not before:
            forgotten = whose_part(parts, things, problem)
            for more in pool.map(lambda thing: split_one(thing, reference, "")[:3], forgotten):
                parts += more
        appointments, free, busy = read_times(true_times(times.result(), problem))
        if free == (DAY_STARTS, DAY_ENDS) and after_work(problem):
            free, busy = (after_work(problem), DAY_ENDS), [day for day in busy if day.lower() != "today"]
        if hours and free == (DAY_STARTS, DAY_ENDS):
            _, free, _ = read_times(true_times(everyday.ask(TIMES, hours, max_words=40), hours))
        # Prism is better at telling them apart than the model that wrote them, and finds bad ones
        kinds = coach.pick_each([f'What kind of step is this: "{part["what"]}"?' for part in parts],
                                f"The whole problem: {problem}", WHAT_KIND, 0.5) if parts else []
    for part, kind in zip(parts, kinds or []):
        part["kind"] = kind or "do"  # if unsure, don't pretend that we can do it
    parts = [part for part in parts if part["kind"] != "drop" and not get_close_matches(
        part["what"].lower(), [other["what"].lower() for other in appointments if other["what"]], cutoff=0.7)] or (
        [] if appointments else parts[:1])
    # Only orders would be no help. So if one problem has nothing for us to make, prepare something for it
    if (parts and len(things) < 2 and not any(part["kind"] in ("message", "call", "make") for part in parts)
            and not everyday.is_schoolwork(problem)):
        useful = USEFUL.get(coach.pick("What could an assistant write for this person that would really help with this?",
                                       problem, {name: about for name, (_, about) in USEFUL.items()}, sure=0.6))
        same = next((part for part in parts if re.search(r"(?i)^(prepare|plan|list|make|outline) |what to say", part["what"])),
                    None)
        if useful and useful[0] and same:  # it is on the plan already, and we can do it
            same["kind"] = "make"
        elif useful and useful[0]:
            parts.insert(0, {**parts[0], "what": useful[0], "kind": "make", "minutes": 5, "about": problem})
    return add_missing(in_order(once_each(parts), problem), problem) + appointments, free, busy


# What we can write if the plan has nothing for us: its name, and when it helps
USEFUL = {
    "days": ("A simple plan for the first week", "A plan for each day, for a habit or goal such as health, sleep, money or "
             "learning something"),
    "list": ("A checklist of what you need", "A checklist, for one big thing with many small things in it, such as moving "
             "house, packing, guests, a trip or a party"),
    "words": ("What you could say", "Words to say, for an interview, a speech, a toast or a hard talk with someone"),
    "none": ("", "Nothing: it is a simple chore, a repair, a bill, health advice, papers or forms, or it is studying, "
             "a project, a thesis or other schoolwork"),
}


def if_possible(ask, *more):
    """For an extra question. If Sarvam is busy, go on without it."""
    try:
        return ask(*more)
    except Exception as error:
        print("Going on without an extra answer:", repr(error)[:100])


def best_of(drafts, problem):
    """The draft that Prism likes most. If Prism is busy, take the first one."""
    if len(drafts) == 1:
        return drafts[0]
    plans = ["\n".join(part["what"] for part in draft) for draft in drafts]
    chances = coach.pick_each([f"What is wrong with this plan?\n{plan}" for plan in plans],
                              f"An assistant split someone's problem into parts. They said: {problem}", {
        "good": "Nothing: every part is needed for exactly what they said, nothing that they mentioned is missing, "
                "and the order makes sense",
        "extra": "It has a part that they don't need or never mentioned, or the same thing twice",
        "missing": "Something that they have to do is missing from it",
        "order": "Something comes before what it needs, such as sending something before it is written",
        "vague": "The parts are too vague to help, or only tell them to try harder"}, chance_of="good")
    return drafts[chances.index(max(chances))] if chances else drafts[0]


# "I keep putting it off" says how they feel about the task. As a problem of its own, the model makes up a task for it
ONLY_A_HABIT = re.compile(r"(?i)^\W*(and |but |so )?(i|i'm|i am|i've|i have)? ?(just |always |still |been |really |only )*"
                          r"(keep|kept|keeps|can't|cannot|haven't|have not|never|don't|not|avoiding|delaying|procrastinating|scared|afraid|"
                          r"bored|tired|stressed|lazy|putting|forgetting)\b( (on|to|stop|get|seem|want|feel|like|even|yet|start\w*|begin\w*|begun|"
                          r"put\w*|delay\w*|avoid\w*|forget\w*|postpon\w*|procrastinat\w*|doing|of|it|this|that|them|off|all|myself|motivated|at|again))*\W*$")


def whose_part(parts, things, problem):
    """Note for each part which problem it is for. Returns the problems that the plan forgot."""
    numbers = {str(number): thing for number, thing in enumerate(things)}
    owners = coach.pick_each([f'Which of these is this step for: "{part["what"]}"?' for part in parts],
                             f"Someone said: {problem}", numbers, 0.4)
    if not owners:
        return []
    for part, owner in zip(parts, owners):
        part["about"] = numbers.get(owner, problem)
    left = [thing for number, thing in numbers.items() if number not in owners]
    plan = "\n".join(part["what"] for part in parts)
    answers = left and coach.pick_each(
        [f'What is this: "{thing}"?' for thing in left], f"Someone said: {problem}\n\nTheir plan so far:\n{plan}", {
            "forgotten": "A separate task or problem that they have to deal with, and no step of the plan is about it",
            "covered": "The plan has a step about it",
            "detail": "No task: when they work or are free, an age, a feeling, a reason or a detail of another problem, "
                      "that they keep putting it off or forgetting it, or an appointment to go to"}, 0.5)
    return [thing for thing, answer in zip(left, answers or []) if answer == "forgotten"]


def once_each(parts):
    """One message and one call about the same thing are enough."""
    seen, kept = set(), []
    for part in parts:
        same = (part["about"], part["kind"])
        if part["kind"] not in ("message", "call") or same not in seen:
            kept.append(part)
        seen.add(same)
    return kept


def in_order(parts, problem):
    """The model may plan to return a book before it is in the bag. So Prism looks at every two steps, and a step
    that another one needs is moved in front of it. All the others stay where they are."""
    pairs = [(first, second) for number, second in enumerate(parts) for first in parts[:number]]
    answers = pairs and coach.pick_each(
        [f'Step A: "{second["what"]}". Step B: "{first["what"]}". Which one is done first?' for first, second in pairs],
        f"Someone said: {problem}", {
            "a": "Step A has to be done first. Step B needs it, or A makes no sense any more once B is done",
            "b": "Step B has to be done first",
            "any": "It doesn't matter, or it is not clear"})
    swap = [(second, first) for (first, second), answer in zip(pairs, answers or []) if answer == "a"]
    left, ordered = list(parts), []
    while left:
        waiting = [later["what"] for sooner, later in swap if sooner in left]
        # If two steps wait for each other, just take the first one
        ordered.append(next((part for part in left if part["what"] not in waiting), left[0]))
        left.remove(ordered[-1])
    for sooner, later in reversed(swap):  # what is needed on Thursday has to be ready by then too
        sooner["day"] = later["day"]
    return ordered


def add_missing(parts, problem):
    """With 5 chapters left, the model may stop at chapter 4. So count them here."""
    found = re.search(r"(\d{1,2})\s+(?:more\s+)?(chapter|unit|lesson|module|topic)s", problem.lower())
    numbered = [part for part in parts if found and re.search(rf"{found[2]} (\d+)", part["what"].lower())]
    if not numbered or int(found[1]) > 12:
        return parts
    last = numbered[-1]
    number = int(re.search(r"(\d+)", last["what"][last["what"].lower().index(found[2]):])[1])
    if number > int(found[1]):  # they are numbered another way, such as chapters 6 to 10
        return parts
    more = [{**last, "what": re.sub(rf"(?i)({found[2]} )\d+", rf"\g<1>{n}", last["what"])}
            for n in range(number + 1, int(found[1]) + 1)]
    at = parts.index(last) + 1
    return parts[:at] + more + parts[at:]


WHAT_KIND = {
    "message": "Telling, asking or writing something to a person or company, or talking to them about it, so that a "
               "message could do it",
    "call": "Phoning a company, office, doctor or stranger, or something that is quickest by phone, such as blocking a lost card or "
            "booking a doctor",
    "make": "Something an assistant could write or prepare on paper: an outline, a plan, a list, notes, a "
            "presentation, a budget or a first draft",
    "do": "Something only the person can do: studying, reading, writing their own schoolwork, paying, buying, "
          "phoning family or a friend, searching, applying, cleaning, exercise, going somewhere, or reading and answering messages that the "
          "assistant hasn't seen",
    "drop": "It doesn't help to solve the problem: it only waits, repeats another step, only turns up at an "
            "appointment, works against what they want, or is about something that they never mentioned",
}
PROBLEMS = (
    "Copy out each separate problem in what I say, one line for each, with its day, its details and why it is a "
    "problem. Most people have only one. These examples show what someone says, and the lines:\n"
    "my tap drips and the plumber never comes = My tap drips and the plumber never comes\n"
    "report on tigers due 9 May, 900 words, not begun = Report on tigers due 9 May, 900 words, not begun\n"
    "I'm stressed, Mira's birthday is Monday and I have no gift, and the gas bill is due on the 9th =\n"
    "Mira's birthday is Monday and I have no gift\nThe gas bill is due on the 9th\n\n"
    "Leave out how I feel, when I am free, and appointments that only need me to turn up. Keep my language. "
    "Write only the lines.")
PARTS = (
    "I tell you my problem. Split it into the parts that would solve it, one line for each, at most eight, in "
    "the order to do them. These examples show a problem, and the lines for it:\n"
    "I must give a speech at Leela's wedding on Saturday, and my sink leaks =\n"
    "Message a plumber about the leaking sink | message | 5 | none\n"
    "Outline the speech for Leela's wedding | make | 10 | Saturday\n"
    "Write the speech for Leela's wedding | make | 30 | Saturday\n"
    "Practise the speech aloud | do | 15 | Saturday\n"
    "I have to call the vet = Call the vet | call | 5 | none\n"
    "physics test on Tuesday, 3 chapters left =\nStudy physics chapter 1 | do | 45 | Tuesday\n"
    "Study physics chapter 2 | do | 45 | Tuesday\nStudy physics chapter 3 | do | 45 | Tuesday\n"
    "Solve an old physics test | do | 45 | Tuesday\n"
    "the gas bill is due on the 9th = Pay the gas bill | do | 5 | 9\n"
    "Mira's birthday is Monday and I have no gift = Buy a gift for Mira | do | 30 | Monday\n"
    "report on tigers due 9 May, 900 words =\n"
    "Outline the report on tigers | make | 10 | 9 May\n"
    "Write the start of the tiger report | do | 30 | 9 May\n"
    "Write the middle of the tiger report | do | 45 | 9 May\n"
    "Write the end and check the tiger report | do | 30 | 9 May\n\n"
    "1. What it is, 4 to 9 words, with the exact thing or person I mentioned.\n"
    "2. message: something to write and send. call: a phone call. make: something else to write or plan, such "
    "as an outline, a draft, a list or a budget. do: only my own hands, body or account can do it, such as "
    "paying, buying, cleaning, studying, solving or exercise.\n"
    "3. Minutes, from 5 to 60. If I have several chapters, rooms or sections, each one is a part.\n"
    "4. The last day it must be ready, the way I said it, or none. It is a weekday, a date such as 12 March, "
    "today, tomorrow or day after tomorrow. An exam, a deadline or an appointment is not a part.\n"
    "For something I have to give, write or present, prepare it first. If something on paper would help me, such as a "
    "meal plan, a budget, a packing list, a shopping list or answers to practise, then making it is the first part. "
    "If one part is enough, such as paying a "
    "bill, write only that one. "
    "Add only what is needed to solve it, and never waiting, asking for more time or setting a reminder, because you "
    "remind me anyway. If it is an exercise or a sum, never say in a part which numbers to multiply or divide, or a result. The thing that I have to do is always one of the parts itself. The first part is "
    "small. Write parts 2 to 4 in English. Write only the lines.")
TIMES = (
    "Find the times in what I say, one line for each. These examples show what someone says, and the lines:\n"
    "mornings from 7 to 10 suit me = free | 07:00 | 10:00\n"
    "I can only do it after 8 at night = free | 20:00 | 23:00\n"
    "move it all to the afternoon = free | 12:00 | 17:00\n"
    "You work until 5 = free | 17:00 | 21:00\n"
    "a test on Monday, and I'm at the office till 4 every day = free | 16:00 | 21:00\n"
    "not tonight = busy | today\n"
    "I'm away on Thursday = busy | Thursday\n"
    "I see Dr Khan on Monday at 4 = at | See Dr Khan | Monday | 16:00\n"
    "ring my aunt, and a class today at 5 = at | Class | today | 17:00\n"
    "I hand in my design tomorrow at 9 am = at | Hand in the design | tomorrow | 09:00\n"
    "I have an hour tonight = NONE, because they do have time\n"
    "my report is due on Friday = NONE, because that is only a deadline\n\n"
    "free is for hours when I have time, busy for a day when I have none, and at for an appointment or meeting "
    "with a day and a time that I gave. Write only the lines, or NONE.")


def after_work(text):
    """The hour at which they are free, from "I'm in the office till 6". The model often misses this one."""
    found = re.search(r"\b(?:work|office|college|school|class|classes|job|shift|duty)\b[^.,;\d]{0,20}"
                      r"(?:\btill|\buntil|\bto|\bends? at|\bover at)\s+(\d{1,2})(?:[:.]\d\d)?\s*(pm)?\b(?!\s*(?:st|nd|rd|th|jan|feb|"
                      r"mar|apr|may|jun|jul|aug|sep|oct|nov|dec|am|page|chapter|people))", text.lower())
    hour = int(found[1]) if found else 0
    hour += 12 if 0 < hour < 9 or (hour < 12 and found and found[2]) else 0
    return hour if 12 <= hour < DAY_ENDS else None


def true_times(answer, problem):
    """Keep only the times that they really said. The model takes a deadline for a busy day, and
    sometimes makes up an hour, so the hour must be in their own words."""
    said = {int(number) % 12 for number in re.findall(r"\d{1,2}", problem)}
    lines, questions, sure, seen = [], [], [], set()
    for line in everyday.clean_lines(answer):
        name, *cells = [cell.strip() for cell in line.split("|")]
        cells = [*cells[:-2], everyday.english_day(cells[-2]), cells[-1]] if name.lower() == "at" and len(cells) > 1 else cells
        name, hour = name.lower(), re.match(r"(\d{1,2}):", cells[-1] if name == "at" and cells else
                                            cells[0] if cells else "")
        named = re.search("morning|afternoon|evening|night|subah|dopahar|shaam|raat|सुबह|दोपहर|शाम|रात",
                          problem.lower())
        if name in ("free", "at") and (not hour or int(hour[1]) % 12 not in said
                                       and not (name == "free" and named)):
            continue
        if name == "at":  # call it what they called it: the piece of their sentence with that hour in it
            pieces = re.split(r"[,.;।]|\band\b|\balso\b|\baur\b|और", problem)
            own = next((piece.strip() for piece in pieces
                        if any(int(n) % 12 == int(hour[1]) % 12 for n in re.findall(r"\d{1,2}", piece))), cells[0])
            if tuple(cells[1:]) in seen:
                continue
            seen.add(tuple(cells[1:]))
            if re.search(r"\b(submi|due|deadline|hand|last date)", own.lower()):  # not an appointment
                sure.append(" | ".join(["due", *cells[1:]]))
                continue
            line = " | ".join(["at", own, *cells[1:]])
        if name == "free" and len(cells) == 2:  # they named the hour or the part of the day themselves
            sure.append(line)
            continue
        question = {"busy": f"Does this person say that they have no time on {', '.join(cells)}?",
                    "at": f"Is this an appointment, a meeting or an event at a set time: {line[4:]}?"}.get(name)
        if question:
            lines.append(line)
            questions.append(question)
    answers = questions and coach.pick_each(questions, f"The person said: {problem}", {
        "yes": "Yes", "no": "No, or it is only a deadline, an exam day, or the time by which something must be handed in, sent or "
              "paid"}, 0.5)
    return "\n".join(sure + [line for line, answer in zip(lines, answers or []) if answer == "yes"])


def names_problem(text):
    """False if there is nothing to solve or do: only a feeling, a greeting or small talk."""
    if MOCK or budget.used_up():
        return coach.is_task(text)
    return coach.pick("Does this person name something that has to be done, solved or arranged?", text[:3000], {
        "yes": "Yes: a task, chore, deadline, goal, appointment or practical problem, a fight, someone who annoys "
               "them, or too little money, food or time. One word such as essay or bank is enough",
        "no": "No: only a feeling such as being sad or lonely, a greeting, thanks, small talk, a question about "
              "the app, random letters, or so vague that nobody could help, such as everything or life"},
        sure=0.8) != "no"


def from_example(line, problem):
    """True if the model copied something from the examples in our prompts."""
    names = ("tiger", "leela", "mira", "gas bill", "tap drips", "sink", "dr khan", "physics", "the vet")
    return any(name in line.lower() and name not in problem.lower() for name in names)


def one_text(wish):
    """They only want a text from us, such as a toast. The same answer as split_up(), with one part."""
    what = wish.strip().rstrip(".!")
    return [{"what": what[:1].upper() + what[1:90], "about": wish, "kind": "make", "minutes": 10, "day": "none",
             "time": "none"}], (DAY_STARTS, DAY_ENDS), []


def we_can_write(parts, thing):
    """The model often says that only they can write a text. We can, unless it is schoolwork. A speech needs no outline
    first, because we write all of it."""
    writes = [part for part in parts if part["kind"] == "do" and re.match(r"(?i)(write|draft|compose)\b", part["what"])]
    if writes and not everyday.is_schoolwork(thing):
        for part in writes:
            part["kind"] = "make"
    speech = [part for part in parts if part["kind"] == "make" and TO_MANY.search(part["what"])]
    return [part for part in parts if part not in speech[1:]]


def split_one(thing, reference, before):
    for think in ("none", "none", "low"):  # thinking takes 15 seconds, so only if it must
        parts = [part for part in read_parts(everyday.ask(PARTS, thing, reference, before, max_words=220,
                                                          think=think))
                 if before or not from_example(part["what"], thing)]
        if parts:
            return [{**part, "about": thing} for part in we_can_write(parts, thing)]
    return [{"what": thing[:60], "about": thing, "kind": "do", "minutes": 25, "day": "none", "time": "none"}]


# The app reminds them anyway, medicine is not our business, and thinking is not a step
NOT_A_PART = re.compile(r"(?i)\b(set|put|add|create|make|laga\w*)\b.{0,30}\b(reminder|alarm)\b|\breminder (set|laga)|"
                        r"\btake\b.{0,20}\b(medicine|painkiller|tablet|pill)|^(think (about|of)|remember to|try to|stay|relax|take a (deep )?breath)\b")


def read_parts(answer):
    parts = []
    for line in everyday.clean_lines(answer):
        cells = [cell.strip() for cell in line.split("|")]
        if len(cells) == 4 and cells[0] and cells[1].lower() in KINDS and not NOT_A_PART.search(cells[0]):
            minutes = re.search(r"\d+", cells[2])
            parts.append({"what": cells[0].strip(" ."), "kind": cells[1].lower(), "day": everyday.english_day(cells[3]), "time": "none",
                          "about": "", "minutes": min(60, max(5, int(minutes.group()))) if minutes else 25})
    return parts[:8]


def read_times(answer):
    appointments, free, busy = [], (DAY_STARTS, DAY_ENDS), []
    for line in everyday.clean_lines(answer):
        name, *cells = [cell.strip() for cell in line.split("|")]
        if name.lower() == "busy" and cells:
            busy.append(cells[0])
        elif name.lower() == "free" and len(cells) == 2:
            hours = [re.match(r"(\d{1,2}):", cell) for cell in cells]
            if all(hours) and int(hours[0][1]) < int(hours[1][1]) <= 24:
                free = int(hours[0][1]), int(hours[1][1])
        elif name.lower() == "due" and len(cells) == 2:  # not in their day, but everything must be ready by then
            appointments.append({"what": "", "about": "", "kind": "due", "minutes": 0, "day": cells[0], "time": cells[1]})
        elif name.lower() == "at" and len(cells) == 3 and re.fullmatch(r"\d{1,2}:\d\d", cells[2]):
            appointments.append({"what": cells[0], "about": "", "kind": "fixed", "minutes": 30, "day": cells[1],
                                 "time": cells[2]})
    return appointments, free, busy


def make_schedule(parts, free, busy, others=(), start=None):
    """Give every part a time that is free. others is what is already in their schedule.
    Returns the parts with id, start, by and late filled in."""
    today = start or now()
    taken = [(datetime.fromisoformat(other["start"]), other["minutes"]) for other in others]
    closed = {day.date() for name in busy if (day := everyday.find_day(name, today, 23, 59))}
    placed, waiting, limits = [], [], {}  # limits: for some days, the hour at which things must be ready
    for step, part in enumerate(parts):
        exact = re.fullmatch(r"(\d{1,2}):(\d\d)", part["time"])
        hour, minute = (int(exact[1]) % 24, int(exact[2]) % 60) if exact else (DAY_STARTS, 0)
        day = everyday.find_day(part["day"], today, hour, minute)
        if exact and not day:
            day = everyday.find_day("today", today, hour, minute)
        if day and part["kind"] in ("fixed", "due"):
            limits[day.date().isoformat()] = min(day, limits.get(day.date().isoformat(), day))
        if part["kind"] == "due":
            continue
        part = {"id": uuid.uuid4().hex, "step": step, "moved": 0, "late": False, "starter": "", "by": None,
                **{key: part[key] for key in ("what", "kind", "minutes", "about")}}
        if day and (exact or part["kind"] == "fixed"):  # they said exactly when
            part["start"], part["exact"] = day.isoformat(), True
            taken.append((day, part["minutes"]))
            placed.append(part)
        else:
            part["exact"], part["by"] = False, day and day.date().isoformat()
            waiting.append(part)
    # Spread things out if that is in time. If not, fill the days, and in the end also use the late
    # evening. Never use a day on which they have no time: then it is late, and we say so
    for most, hours, office in ((MOST_A_DAY, free, True), (99, free, True), (99, free, False),
                                (99, (free[0], max(free[1], 23)), False)):
        result = fit_in(waiting, taken, hours, closed, today, most, limits, office)
        if not any(part["late"] for part in result):
            break
    return sorted(placed + result, key=lambda part: part["start"])


def is_office_call(part):
    """A call to a dentist or a bank only makes sense when they are open. Family and friends pick up later too."""
    return part["kind"] == "call" or bool(re.search(
        r"(?i)\b(call|phone|ring|visit|go to)\b.*\b(bank|doctor|dentist|clinic|hospital|vet|office|company|shop|school|college|library|"
        r"post office|plumber|electrician|mechanic|garage|salon)\b", part["what"]))


def fit_in(waiting, taken, free, closed, today, most, limits=None, office=True):
    """Put each part into the first gap that is long enough. office is False if keeping to opening hours made it late."""
    taken, result, counts, after = list(taken), [], {}, {}  # after: what waits for a call that is tomorrow
    # The next five minutes, so 14:41 becomes 14:45
    earliest = today.replace(second=0, microsecond=0) + timedelta(minutes=-today.minute % 5)
    first_day = earliest.date().isoformat()
    # What is due first goes first. A part that others wait for, such as updating the CV before sending it, is
    # as urgent as they are
    urgent, soonest = {}, {}
    for part in reversed(waiting):
        same = part["about"] or part["id"]
        urgent[part["id"]] = soonest[same] = min(part["by"] or "9999", soonest.get(same, "9999"))
    order = sorted(waiting, key=lambda part: urgent[part["id"]])
    for part in order:
        same = part["about"] or part["id"]
        length, start = timedelta(minutes=part["minutes"]), max(earliest, after.get(same, earliest))
        hours, calls = free, office and is_office_call(part)
        if calls and min(free[1], OPEN[1]) > max(free[0], OPEN[0]):  # or they only have time in the evening
            hours = max(free[0], OPEN[0]), min(free[1], OPEN[1])
        while (start.hour < hours[0] or start + length > start.replace(hour=0, minute=0) + timedelta(hours=hours[1])
               or calls and start.weekday() == 6 or start.date() in closed or counts.get(start.date(), 0) >= most
               or any(start < other + timedelta(minutes=minutes) + BREAK and other < start + length + BREAK
                      for other, minutes in taken)):
            start += timedelta(minutes=5)
        # It must be ready the day before, or on the day itself if that is today
        last = part["by"] and max(part["by"], first_day)
        ready = (limits or {}).get(last)  # an interview at 10 needs everything done before 10
        late = bool(last) and (start.date().isoformat() > last or bool(ready) and start + length > ready)
        result.append({**part, "start": start.isoformat(), "late": late})
        taken.append((start, part["minutes"]))
        counts[start.date()] = counts.get(start.date(), 0) + 1
        if calls or same in after:  # the shop is closed now, but everything else needn't wait for that
            after[same] = max(after.get(same, start), start)
        else:
            earliest = max(earliest, start)  # keep the order they belong in
    return result


def as_lines(parts):
    """The parts in the model's own format, for when they want something changed."""
    def day(part):
        by = part["by"] and datetime.fromisoformat(part["by"])
        return f"{by.day} {by:%B %Y}" if by else "none"
    return "\n".join(f"{part['what']} | {part['kind']} | {part['minutes']} | {day(part)}" for part in parts)


def change(request, schedule):
    """They want their schedule different, such as "not tonight" or "gym at 7 tomorrow". New times are
    done here. The model only helps if they want other parts."""
    loose, fixed = [part for part in schedule if not part["exact"]], [p for p in schedule if p["exact"]]
    if MOCK or budget.used_up():
        appointments, free, busy = [], (DAY_STARTS, DAY_ENDS), ["today"] if "tonight" in request else []
    else:
        appointments, free, busy = read_times(true_times(everyday.ask(TIMES, request, max_words=80), request))
    for new in [new for new in appointments if new["kind"] == "fixed"]:
        # The part that shares the most words with what they said
        words = set(re.findall(r"\w{3,}", request.lower())) - {"the", "and", "for", "move", "put"}
        shared = lambda part: len(words & set(re.findall(r"\w{3,}", part["what"].lower())))
        match = max(schedule, key=shared, default=None)
        if match and shared(match):
            when = everyday.find_day(new["day"], now(), *map(int, new["time"].split(":")))
            if when:
                match.update(start=when.isoformat(), exact=True, late=False)
                if match.get("first"):  # a reminder that repeats counts from here now
                    match["first"] = when.isoformat()
        else:
            fixed += make_schedule([new], free, busy, schedule)
    if any(new["kind"] == "fixed" for new in appointments):
        return sorted([part for part in loose + fixed], key=lambda part: part["start"])
    if not busy and free == (DAY_STARTS, DAY_ENDS):  # they want other parts, not other times
        if MOCK or budget.used_up():
            return schedule
        new = split_one(request, "", as_lines(loose))
        for part in new:
            part["about"] = next((old["about"] for old in loose if old["what"] == part["what"]), request)
        return keep_work(make_schedule(new, free, busy, fixed), loose) + fixed
    again = [{**part, "day": day_name(part["by"]), "time": "none"}
             for part in sorted(loose, key=lambda part: part.get("step", 0))]  # in the order they belong in
    return sorted(keep_work(make_schedule(again, free, busy, fixed), loose) + fixed, key=lambda p: p["start"])


def start_later(schedule, begin):
    """They need the sleep, so everything before this time that isn't fixed moves to later."""
    early = [part for part in schedule if not part["exact"] and part["start"] < begin.isoformat()]
    others = [part for part in schedule if part not in early]
    again = [{**part, "day": day_name(part["by"]), "time": "none"} for part in early]
    new = make_schedule(again, (min(begin.hour, DAY_ENDS - 2), DAY_ENDS), [], others, start=begin)
    return sorted(keep_work(new, early) + others, key=lambda part: part["start"])


def day_name(by):
    day = by and datetime.fromisoformat(by)
    return f"{day.day} {day:%B %Y}" if day else "none"


def keep_work(new, old):
    """A part that stays keeps its number and what was already made for it."""
    before = {part["what"]: part for part in old}
    kept = ("id", "group", "starter", "moved", "goal", "sub", "from_list")
    return [{**part, **{key: before[part["what"]][key] for key in kept if key in before[part["what"]]}}
            if part["what"] in before else {**part, "group": old[0]["group"] if old else ""} for part in new]


def move(part, schedule, today=None):
    """Later, please. It gets the next free time, at least two hours from now."""
    today = today or now()
    part = {**part, "moved": part["moved"] + 1, "exact": False}
    if part["moved"] >= 3:  # it was probably too big
        part["minutes"] = min(part["minutes"], 15)
    going = [part]
    for _ in range(2):
        others = [other for other in schedule if other["id"] not in {one["id"] for one in going}]
        taken = [(datetime.fromisoformat(other["start"]), other["minutes"]) for other in others]
        moved = fit_in(going, taken, (DAY_STARTS, DAY_ENDS), set(), today + timedelta(hours=2), 99)
        # What builds on it goes along: nobody can practise a speech before it is written
        going += [other for other in others if part["about"] and other["about"] == part["about"] and not other["exact"]
                  and other.get("step", -1) > part.get("step", 0) and other["start"] < moved[0]["start"]]
        if len(going) == 1:
            break
    return (sorted([*others, *moved], key=lambda other: other["start"]),
            next(other for other in moved if other["id"] == part["id"]))


def what_now(said, plan=""):
    """What they mean when they talk about their schedule or the part they are doing. plan is what is on it."""
    if MOCK or budget.used_up():
        for word, result in (("done", "done"), ("later", "later"), ("stuck", "stuck"), ("new:", "problem"), ("hello", "chat"),
                             ("what's next", "ask")):
            if word in said.lower():
                return result
        return "change"
    return coach.pick("An assistant made this person a schedule or a first draft. What do they want now?", f"On it:\n{plan[:1500]}\n\nNow they say: {said[:2000]}", {
        "done": "They say that something on it is finished, paid, sent or not needed any more. Only yes or okay is not this",
        "later": "They can't or don't want to do it now, are too tired or busy, or want it or a reminder another time, "
                 "without saying when",
        "change": "They want something in it different: another time, day, order, length, tone, language or part. Or they "
                  "say when they are away, busy or free",
        "stuck": "They have a question about the work itself, don't understand it, or something doesn't work",
        "problem": "They tell about another problem or task, and nothing like it is on it yet",
        "ask": "They only want to know what is on their schedule: what comes next, when something is, or how much there is to do",
        "chat": "Nothing about it: a greeting, thanks, okay, yes, a compliment, testing the microphone, a mood, or a question "
                "about the assistant itself, such as who it is or what it can do",
    }, sure=0.4) or "chat"  # if unsure, never change something


def tell_plan(question, schedule, language=None):
    """The answer to "what's next?" or "when is the call?". Only what is really on their schedule."""
    today = now().date()
    def line(part):
        start = datetime.fromisoformat(part["start"]); days = (start.date() - today).days
        day = {0: "today", 1: "tomorrow"}.get(days, f"on {start:%A} {start.day} {start:%B}")
        return f"{part['what']}, {day} at {everyday.clock(start)}, takes {part['minutes']} minutes"
    lines = [line(part) for part in sorted(schedule, key=lambda part: part["start"])]
    simple = f"Next: {lines[0]}." + (f" After that, {len(lines) - 1} more." if len(lines) > 1 else "")
    if MOCK or budget.used_up():
        return simple
    plan = f"It is {now():%A}, {everyday.clock(now())} now.\n" + "\n".join(lines)
    try:
        answer = everyday.ask("Answer my question about my own plan in at most 40 words, and only from the plan. Copy every time "
                              "exactly. If I ask what I have to do, name the next things in order, with their times. Don't give "
                              "advice.", question, plan, max_words=40, language=language)
    except Exception as error:
        print("Reading out the plan without the model:", repr(error)[:100])
        return simple
    return simple if everyday.made_up(answer, plan) else answer


def about_time(said):
    """True if they want another day or hour, and not another text."""
    if MOCK or budget.used_up():
        return "tonight" in said.lower() or "away" in said.lower()
    return coach.pick("Someone looks at a task and a text that was made for it. What do they want to change?", said[:1000], {
        "time": "When it happens: they are away, busy or free, or want another day or hour",
        "text": "The text or the task itself: what it says, how long it is, its tone, its language, or a fact in it"}, sure=0.7) == "time"


def as_part(when, repeat, what):
    """A reminder that they agreed to, as a part of their day. We never move it, because they chose the time."""
    name = uuid.uuid4().hex
    return {"id": name, "group": name, "what": what, "kind": "do", "minutes": 5, "start": when.isoformat(), "by": None,
            "exact": True, "late": False, "moved": 0, "starter": "", "about": "", "often": repeat,
            "first": when.isoformat()}


def next_time(part, today=None):
    """The same reminder on its next day, or None if it was only for once."""
    if part.get("often", "once") == "once":
        return None
    # Counted from the first day, so that the 31st stays the 31st, and "later today" doesn't change tomorrow
    first, last = datetime.fromisoformat(part["first"]), max(datetime.fromisoformat(part["start"]), today or now())
    if part["often"] == "daily":
        start = first + timedelta(days=(last.date() - first.date()).days + 1)
    else:
        start = subs.after(first, part["often"], last + timedelta(days=1))
    return {**part, "start": start.isoformat(), "exact": True, "late": False}


def coming(schedule, most=7):
    """For the notifications: a reminder that repeats is there several times, so it also rings if nobody opens the app."""
    result = []
    for part in schedule:
        for _ in range(most if part.get("often", "once") != "once" else 1):
            result.append(part)
            part = next_time(part, datetime.fromisoformat(part["start"]))
    return sorted(result, key=lambda part: part["start"])


def move_missed(schedule, today=None):
    """What was not done in time gets a new time, without a fuss. If it has moved three times it was
    probably too big, so it gets shorter. Returns (schedule, what was moved)."""
    today = today or now()
    ends = lambda part: datetime.fromisoformat(part["start"]) + timedelta(minutes=part["minutes"])
    schedule = [next_time(part, today) if part.get("often", "once") != "once" and ends(part).date() < today.date() else part
                for part in schedule]
    missed = [part for part in schedule if ends(part) < today and not part["exact"]]
    # An appointment can't be moved by us. It stays until the end of its day
    rest = [part for part in schedule if ends(part) >= today
            or part["exact"] and ends(part).date() == today.date()]
    if not missed:
        return rest, []
    for part in missed:
        part["moved"] += 1
        if part["moved"] >= 3:
            part["minutes"] = min(part["minutes"], 15)
    taken = [(datetime.fromisoformat(part["start"]), part["minutes"]) for part in rest]
    moved = fit_in(missed, taken, (DAY_STARTS, DAY_ENDS), set(), today, 99)
    return sorted(rest + moved, key=lambda part: part["start"]), moved


# ---------------------------------------------------------------- doing the first part
# Words to say aloud. The model likes to give advice about them, so it has to be told exactly
TO_MANY = re.compile(r"(?i)\b(toast|speech|bhashan|farewell|vote of thanks|welcome address)\b")
TO_ONE = re.compile(r"(?i)\b(say|tell|words|script|talk|introduc\w+|apolog\w+)\b")
SPOKEN = ("Write exactly what I say at that moment, word for word, 50 to 100 words. The moment is now. {who} Say what I came to say, and "
          "end warmly. Never mention that I have to say this, promised it, am nervous or don't know what to say, because "
          "they mustn't know that. No advice to me. For a fact about me that you don't know, such as my name or what I "
          "studied, write ___. Write only my words.")
ONE = ("Only the person that this is about listens, such as my boss, my parents, my partner or the interviewer. I start with Hello, "
       "and always say you to them, never everyone, he or she.")
def within(budget_lines, said):
    """The model is bad at adding up, so leave out the last things until the budget fits the money they have."""
    has = max([float(number.replace(",", "")) for number in re.findall(r"\d[\d,]*", said)], default=0)
    lines, amounts = budget_lines.splitlines(), lambda line: [float(n.replace(",", "")) for n in re.findall(r"\d[\d,]*", line)][-1:]
    while has >= 100 and sum(sum(amounts(line)) for line in lines) > has:
        lines.remove(next(line for line in reversed(lines) if amounts(line)))
    return "\n".join(lines)


SPEECH = ("Write the whole speech, word for word, the way I say it aloud. Many people listen, and I greet them first. It has 120 to 180 words "
          "in four or five short paragraphs, with no headings. It says something true about such a day or such a person, has one place "
          "for my own story, written as ___ and in brackets what kind of story fits there, and ends with a wish. Simple words, short "
          "sentences, and nothing that everyone says. The day of the speech is now. It never says that I promised it, have to do it or "
          "am nervous, how long I know someone, or what they did for me.")
# What the finished thing looks like. The first one that fits counts
SHAPES = {
    r"outline|slide|presentation|deck|agenda": "Write five to eight lines, one for each slide or part, in the order that they come: "
        "a short name, a colon, and one or two full sentences, all on one line. They are the words that I can really say or show there, "
        "about the subject itself, and never what I am going to do or that I have to do this. The names say what each part is about, are "
        "all different, and have no numbers.",
    r"budget": "Write at most seven lines, each with one thing, a colon and its amount in rupees, all on one line, with what I need most first. "
        "Together they are not more than what I have.",
    r"list|pack|checklist|shopping|ideas|questions": "Write eight to twelve short lines and then stop, one thing on each line, the most important first, with how many or "
        "which kind where that helps. Only name the thing, without a word such as pack, take or buy. Think of what people forget too.",
    r"plan|schedule|routine|menu|week": "Write one line for each day or step: which one it is, a colon, and exactly what to do. Make the "
        "first ones easy.",
    r"poem|\bsong|rhyme|kavita|shayari": "Write three or four verses of four lines each, with an empty line between them, and then stop. "
        "Every verse has its own picture, and nothing is in it that is on every card.",
    r"caption|slogan|\btitle|\bname for|tagline": "Write five different ones, one on each line, from short to longer.",
    r"letter|application|statement|\bbio\b|invitation|article|\bpost\b|story": "Write all of it, 80 to 250 words, in the usual form for such a "
        "text. Where it needs something that I didn't say, such as a name, a date, a reason or where I worked, write ___.",
    r"": "It is as long as such a thing usually is, and at most 200 words."}


def do_it(part, reference="", so_far="", wish="", language=None, facts=""):
    """Make the thing itself: the message, the words for a call, the outline. Returns "" for
    something that only they can do, such as cleaning."""
    what, kind, problem = part["what"], part["kind"], part["about"]
    if kind not in ("message", "call", "make"):
        return ""
    if budget.used_up() and not MOCK:
        return so_far  # nothing made up, and what they have stays as it is
    if MOCK:
        return "More of it, as you asked." if wish else "1. Why bees matter\n2. How a hive works\n3. What we can do"
    if kind == "message":
        if so_far:
            return everyday.write_message(wish, "", so_far)
        return everyday.write_message(f"{what}. {problem}", reference, grumble=True)
    school = everyday.is_schoolwork(f"{problem}\n{what}")
    if kind == "call":
        said = ("Write the words that I say on this phone call, speaking to the person who picks up. This example "
                "shows a call, and the words for it:\n"
                "call the courier about my lost parcel =\nHello, this is ___. I'm calling about a parcel that never "
                "arrived.\nCan you check where it is, please?\nIf they can't: Who can I ask, and when?\n\n"
                "book a haircut =\nHello, this is ___. I'd like to book a haircut.\nIs there a free time this week?"
                "\nIf they can't: When is the next free time?\n\n"
                "Say only what this one call is about, not how I feel about calling. If I don't say why I call a "
                "doctor, dentist or salon, it is to book an appointment.")
    elif school:
        said = ("Set this up for me, so that I can start filling it in. It is schoolwork, so never give an "
                "answer or a fact. Write four to six lines. Each has a short heading about the subject itself, a "
                "colon, and one question about the subject that I answer in my own words. This example shows "
                "the task, and the lines for it:\n"
                "outline an essay on the moon landing =\nBefore the landing: Why did people want to go there?\n"
                "The journey: What was hard about it?\nThe day itself: What happened, step by step?\n"
                "Afterwards: What changed because of it?\nMy view: Was it worth it?\n\n"
                "Never ask about the task, such as when it is due or what I have done.")
    elif TO_ONE.search(what) and not TO_MANY.search(what) and not re.search(r"(?i)outline|slide|presentation|\blist", what):
        said = SPOKEN.format(who=ONE)
    else:
        shape = next(shape for word, shape in SHAPES.items() if re.search(word, what.lower()))
        if TO_MANY.search(what) and not re.search(r"(?i)slide|presentation|\blist", what):
            shape = SPEECH  # also for "outline the toast", because the whole speech helps more than an outline
        said = (f"Do this for me now, and give me the finished thing, ready to use. {shape} Fill it with your own good ideas that "
                "fit me, so that it is useful right away. Stop when it is complete, with no tips or notes after it. But never "
                "make up a fact about me, such as my job, my past, a name or something that happened. If it can't do without "
                "one, write ___ in its place, at most twice. Never say what I have or don't have yet, and add nothing medical "
                "or legal, such as a test or a medicine. If I gave an amount of money or a day, stay within it.")
    if "Write only my words" not in said:
        said += (" It is only for this part, so leave out my other problems. Never tell me how to do it or what to "
                 "do next, and don't talk about it. Write only the thing.")
    request = f"The part to do: {what}\nWhat I said about it: {problem}"
    if re.search(r"(?i)\b(day|days|week|weeks|month|daily|habit|trip|routine|schedule)\b", f"{what} {problem}"):
        request += f"\nToday is {now():%A}, but never write that."
    if facts and kind == "make":
        request += f"\nWhat you know about me. Leave it out unless it changes this part:\n{facts}"
    if so_far:
        request += f"\n\nWhat you made so far:\n{so_far}\n\nWhat I want now: {wish}\nWrite the whole thing again."
    made = coach.best_of(request, lambda: everyday.ask(said, request, reference, max_words=260, language=language),
                         lambda text: how_right(text, request))
    chance = how_right(made, request)
    if chance < 0.5:
        print("It gave advice, made something up or left it empty, so asking again")
        again = if_possible(lambda: everyday.ask(said + " Your last try was advice, was mostly empty, or said something about me that I "
                             "never told you.", request, reference, max_words=260, language=language))
        made = again if again and how_right(again, request) > chance else made
    made = re.sub(r"(?im)^heading \w+:?\s*\n?", "", made.replace("**", ""))
    made = re.sub(r"(?im)^\W*(note\b|<|here is|here's|you need to|fill in|(use|leave|keep) .{0,12}gap).{0,90}$\n?", "", made)
    made = re.sub(r"^.*=\s*\n", "", made.strip())  # it copies the first line of our example
    made = re.sub(r"(?im)^\W*(today is \w+|\w+day is the day|(fill|use|leave) .{0,8}gaps?\b.*|_+ for gaps?)\W*$\n?", "", made)  # or our rules
    made = re.sub(r"\n\s*\n", "\n" if school or kind == "call" or made.count("\n\n") > 4 else "\n\n", made)
    made = re.sub(r"(?im)^\W*(gaps?|note|extras?|_+)\b[^\n]{0,12}_{2,}.*$\n?|^\W*gap\W*_*\W*$\n?", "", made)
    made = re.sub(r"(?m)^([^:\n]+:[^:\n]*\S):[ \t]*$", r"\1", made)  # "Day 1: buy a card:" needs only the first one
    if re.search(r"(?i)\blist|pack", what):
        made = re.sub(r"(?m)^\W*_{2,}\W*$\n?", "", made)  # nobody needs an empty line in a list
    if "budget" in what.lower():
        made = within(made, problem)
    # Two gaps in a row are enough
    return re.sub(r"(?:^\W*_{2,}[^\n]{0,20}$\n?){3,}", "___\n___\n", made, flags=re.M).strip()


def how_right(made, request):
    """How likely it is that this is the thing they need: not advice, not empty, and nothing in it that they never
    said. If Prism is busy, trust it."""
    chances = coach.pick_each(
        ["Someone asked an assistant to make something for them. What is wrong with it?"],
        f"{request}\n\nThey got:\n{made[:3000]}",
        {
            "fine": "Nothing: it is the thing itself or a good start of it, such as a text, list, outline, plan, "
                    "script or questions. A few gaps to fill in, headings and ideas are fine",
            "advice": "It tells them how to do it themselves, gives orders, or only promises to do it",
            "empty": "It is hardly any use: mostly gaps, or it only repeats what they said",
            "made_up": "It claims that something happened to them, or was said or done, that they never told",
        }, chance_of="fine")
    return chances[0] if chances else 0.5
