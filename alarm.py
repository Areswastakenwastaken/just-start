"""When to get up tomorrow. It looks at when you fall asleep, what comes first, and the work that doesn't fit yet.

Python works all of it out, not the model. So it costs nothing, and nothing about your sleep leaves the device.
When you sleep is kept with the other things that the app knows about you, where you can see and delete it."""
import re
from datetime import datetime, timedelta

from store import now

READY = 60  # minutes between getting up and the first thing, unless they said something else
ENOUGH, LEAST, MOST = 8 * 60, 7 * 60, 9 * 60  # minutes of sleep
USUAL = {"10 PM": 22, "11 PM": 23, "12 AM": 0, "1 AM": 1, "2 AM": 2}  # the buttons, for people who don't type
FACTS = ("You usually fall asleep at ", "You get ready in ")


def fact(hour, minute=0):
    return f"{FACTS[0]}{datetime(2000, 1, 1, hour, minute):%I:%M %p}".replace(" at 0", " at ")


def understand(said):
    """Facts from what they said, such as "I sleep at 1 and need 30 minutes to get ready"."""
    text, facts = said.lower().replace("midnight", "12 am"), []
    minutes = re.search(r"(\d{1,3})\s*(?:min|मिनट)", text)
    if minutes:
        text = text.replace(minutes[0], "")
        facts.append(f"{FACTS[1]}{min(180, max(5, int(minutes[1])))} minutes")
    found = re.search(r"(half past )?(\d{1,2})(?:[:.](\d\d))?(?:\s*([ap])\.?m\b)?", text)
    if found and int(found[2]) < 25 and int(found[3] or 0) < 60:
        hour = int(found[2]) % 24
        if found[4]:  # they said am or pm
            hour = hour % 12 + (12 if found[4] == "p" else 0)
        elif 6 <= hour <= 12:  # 11 is late in the evening, but 1 is after midnight
            hour = (hour + 12) % 24
        facts.insert(0, fact(hour, int(found[3] or 0) or (30 if found[1] else 0)))
    return facts


def known(me):
    """When they fall asleep, as (hour, minute), and how many minutes they need to get ready."""
    told = " ".join(me["facts"])
    bed = re.search(FACTS[0] + r"(\d+:\d\d [AP]M)", told)
    bed = bed and datetime.strptime(bed[1], "%I:%M %p")
    ready = re.search(FACTS[1] + r"(\d+)", told)
    return bed and (bed.hour, bed.minute), int(ready[1]) if ready else READY


def next_sleep(bed, today):
    """The next time that they fall asleep. If that was a few hours ago, they are up late, so it is now."""
    asleep = today.replace(hour=bed[0], minute=bed[1], second=0, microsecond=0)
    if asleep < today - timedelta(hours=5):
        asleep += timedelta(days=1)
    elif asleep > today + timedelta(hours=19):
        asleep -= timedelta(days=1)
    return max(asleep, today.replace(second=0, microsecond=0))


def work_out(schedule, bed, ready=READY, today=None):
    """The best time for the alarm, and why."""
    asleep = next_sleep(bed, today or now())
    start = lambda part: datetime.fromisoformat(part["start"])
    first = next((part for part in sorted(schedule, key=start)
                  if asleep + timedelta(hours=2) < start(part) < asleep + timedelta(hours=20)), None)
    # Work that will be late gets extra time in the morning, but never less than seven hours of sleep
    extra = sum(part["minutes"] for part in schedule if part["late"]) if first else 0
    latest = start(first) - timedelta(minutes=ready) if first else asleep + timedelta(minutes=ENOUGH)
    up = min(latest, max(latest - timedelta(minutes=extra), asleep + timedelta(minutes=LEAST)),
             asleep + timedelta(minutes=MOST))
    up -= timedelta(minutes=up.minute % 5)
    slept = int((up - asleep).total_seconds() // 60)
    return {"up": up, "asleep": asleep, "slept": slept, "first": first, "extra": extra if up < latest else 0,
            "bed_by": up - timedelta(minutes=ENOUGH), "tired": slept < LEAST - 5,
            "can_move": bool(first) and slept < LEAST - 5 and not first["exact"],
            "well_slept": asleep + timedelta(minutes=ENOUGH + ready)}  # they can start then, after eight hours


def how_long(minutes):
    hours, rest = divmod(minutes, 60)
    return f"{hours} hours" + (f" {rest} minutes" if rest else "")


def in_words(found, clock, today=None):
    """What the coach says about it. clock turns a time into 7:45 AM."""
    line, sleep = f"Set your alarm for {clock(found['up'])}.", how_long(found["slept"])
    if not found["first"]:
        return f"Nothing is waiting for you tomorrow. Sleep 8 hours, and get up at {clock(found['up'])}."
    if found["tired"] and found["bed_by"] > (today or now()):
        return f"{line} That is only {sleep} of sleep, so try to be asleep by {clock(found['bed_by'])}."
    if found["tired"]:
        return f"{line} Go to sleep now, and you still get {sleep}."
    if found["extra"]:
        return f"{line} That gives you time for the work that doesn't fit yet, and {sleep} of sleep."
    return f"{line} You get {sleep} of sleep."
