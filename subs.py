"""Keeps track of subscriptions and other payments that come back: what they cost, and when the next one is.

Bank statements and SMS are worked out here, with normal Python, so nothing of them goes to Sarvam. The model only
reads what you type or say yourself, and receipts from Gmail."""
import csv
import io
import re
import uuid
from collections import defaultdict
from datetime import datetime, timedelta
from difflib import get_close_matches
from statistics import median

import budget
import coach
import everyday
from store import now
from voice import MOCK

# How often: what we call it, how many times a year, and how many days may lie between two payments
OFTEN = {"weekly": ("every week", 52, (6, 8)), "monthly": ("every month", 12, (26, 35)),
         "quarterly": ("every 3 months", 4, (84, 98)), "halfyearly": ("every 6 months", 2, (170, 195)),
         "yearly": ("every year", 1, (350, 380))}
MONTHS = {"monthly": 1, "quarterly": 3, "halfyearly": 6, "yearly": 12}
WARN = 2  # days before a payment

# Services that nearly always come back. One payment to them is enough to ask about it
KNOWN = ("netflix spotify hotstar jiohotstar youtube sonyliv zee5 jiocinema audible kindle canva adobe notion dropbox "
         "openai chatgpt claude anthropic github linkedin microsoft icloud duolingo coursera cultfit cult headspace "
         "zoom figma grammarly midjourney playstation xbox nordvpn truecaller tinder bumble swiggyone zomatogold "
         "licindia lic groww zerodha airtel jio vodafone actfibernet hathway tataplay bsnl").split()
TWO_WORDS = ("google", "amazon", "apple", "tata", "act")  # the word after these says which service it is
# Words in a statement that say how it was paid, and not to whom
NOISE = set("upi pos ach nach ecs dr cr neft imps rtgs txn ref payment payments pay paid to at for from by the of on "
            "india ind pvt ltd limited private billdesk razorpay payu ccavenue cashfree autopay auto debit si mandate "
            "emandate create com www in http https card visa mastercard rupay online purchase transfer bank hdfc icici "
            "sbi axis kotak okaxis oksbi okicici okhdfcbank ybl paytm apl ibl inb netbanking bil bpay recurring standing "
            "instruction subscription charges mumbai bangalore bengaluru delhi gurgaon chennai hyderabad pune singapore "
            "amsterdam stockholm".split())
AUTOMATIC = re.compile(r"auto ?pay|auto.?debit|e?-?mandate|\bnach\b|\bach\b|\becs\b|\bsi\b|standing inst|recurring|subscription", re.I)
MONTH_NAMES = {name: number for number, name in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split(), 1)}
DATE = re.compile(r"\b(?:(\d{4})-(\d{1,2})-(\d{1,2})|(\d{1,2})[/.-](\d{1,2})[/.-](\d{4}|\d{2})|"
                  r"(\d{1,2})[ -]?(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*[ ,'-]*(\d{4}|\d{2}))\b", re.I)
AMOUNT = re.compile(r"(?<![\w.,/-])\d[\d,]*\.\d{2}(?![\d/-])")
RUPEES = re.compile(r"(?:\brs\.?|\binr|₹)\s*(\d[\d,]*(?:\.\d{1,2})?)", re.I)


# ---------------------------------------------------------------- reading a bank statement
def read_date(text):
    """The first date in a text, or None. In India the day comes first."""
    found = DATE.search(text)
    if not found:
        return None
    year, month, day, day2, month2, year2, day3, name, year3 = found.groups()
    parts = (year, month, day) if year else (year2, month2, day2) if year2 else (year3, MONTH_NAMES[name[:3].lower()], day3)
    try:
        return datetime(int(parts[0]) % 100 + 2000, int(parts[1]), int(parts[2]))
    except ValueError:
        return None


def number(text):
    found = re.search(r"\d[\d,]*(?:\.\d+)?", text or "")
    return float(found.group().replace(",", "")) if found else 0.0


def from_table(text):
    """The payments in a table with headings, as banks offer it for download (CSV). None if it is not one."""
    for mark in (",", "\t", ";", "|"):
        rows = [[cell.strip() for cell in row] for row in csv.reader(io.StringIO(text.replace("\0", "")), delimiter=mark)]
        for start, row in enumerate(rows[:40]):
            heads = [cell.lower() for cell in row]

            def column(*words):
                return next((at for word in words for at, head in enumerate(heads) if word in head), None)
            date, what = column("date"), column("narration", "description", "particular", "remark", "details", "merchant", "payee")
            out, amount = column("withdraw", "debit", "paid out", "dr amount"), column("amount")
            kind = column("dr/cr", "cr/dr", "type")
            if date is None or what is None or (out is None and amount is None) or len(
                    {date, what, amount if out is None else out}) < 3:  # each has its own column
                continue
            found = []
            for cells in rows[start + 1:]:
                if len(cells) <= max(date, what, amount if out is None else out):
                    continue
                paid = number(cells[amount if out is None else out])
                is_in = out is None and (kind is not None and len(cells) > kind and cells[kind].lower().startswith("cr"))
                when = read_date(cells[date])
                if when and paid and not is_in and not cells[amount if out is None else out].startswith("+"):
                    found.append((when, cells[what], paid))
            return found
    return None


def from_lines(text):
    """The payments in a statement that was pasted: a date, who got it, the amount and often the balance after it."""
    found, balance = [], None
    for line in text.splitlines():
        when, amounts = read_date(line[:40]), [number(one) for one in AMOUNT.findall(line)]
        if not when or not amounts:
            continue
        paid, left = amounts[0] if amounts[0] else amounts[-2] if len(amounts) > 2 else 0, amounts[-1] if len(amounts) > 1 else None
        came_in = (balance is not None and left is not None and left > balance  # the balance went up
                   or re.search(r"\bcr\b|credit(?!.?card)|salary|refund|interest", line, re.I))
        balance = left if left is not None else balance
        if paid and not came_in:
            found.append((when, AMOUNT.sub(" ", DATE.sub(" ", line)), paid))
    return found


def payments_in(text):
    """Every payment in a statement as (day, words, amount). An empty list if it isn't a statement."""
    found = from_table(text) or from_lines(text)
    return found if len(found) >= 3 else []


def payments_in_sms(messages):
    """The same, from the messages that a bank sends."""
    found = []
    for one in messages:
        text, paid = one["text"], RUPEES.search(one["text"])
        if not paid or re.search(r"\botp\b|credited|received|refund|declined|failed|\bdue\b|offer|cashback", text, re.I) or not re.search(
                r"debited|spent|paid|charged|deducted|auto.?pay|mandate", text, re.I):
            continue
        to = re.search(r"\b(?:to|at|for|towards|info:?|vpa)\s+(?!your|a/?c|acct|the\b|rs\b)([a-z][\w&.@*' -]{2,40}?)"
                       r"(?=\s+(?:on|via|using|from|ref|upi|is|was|has|will|by|and|avl|not)\b|[.,;:(]|\s*$)", text, re.I)
        if to:
            words = to[1] + (" autopay" if AUTOMATIC.search(text) else "")
            found.append((read_date(text) or one["when"].replace(hour=0, minute=0, second=0, microsecond=0), words, number(paid[1])))
    return found


# ---------------------------------------------------------------- which of them come back?
def whose(words):
    """"UPI/612/NETFLIX COM/okaxis" becomes "Netflix", so that all payments to one company go together."""
    words = re.sub(r"@\S+", " ", words.lower())
    names = [word for word in re.findall(r"[a-z][a-z0-9]+", words) if len(word) > 2 and word not in NOISE
             and sum(letter.isdigit() for letter in word) < 3]
    for at, word in enumerate(names):
        if word in KNOWN:
            return word.title()
        if word in TWO_WORDS:
            return " ".join(names[at:at + 2]).title()
    return " ".join(names[:2]).title()


def how_often(days):
    """The rhythm of these days, or None if there is none."""
    gaps = [(after - before).days for before, after in zip(days, days[1:])]
    for name, (_, _, (least, most)) in OFTEN.items():
        if gaps and sum(least <= gap <= most for gap in gaps) >= max(1, len(gaps) * 2 / 3) and least <= median(gaps) <= most:
            return name
    return None


def find_recurring(payments, today=None):
    """The payments that come back and are still going on."""
    today = today or now()
    by_name, found = defaultdict(set), []
    for when, words, amount in payments:
        name = whose(words)
        if name:
            by_name[name].add((when, amount, bool(AUTOMATIC.search(words))))
    last_day = max((when for when, _, _ in payments), default=today)
    for name, all_ in by_name.items():
        automatic, known = any(one[2] for one in all_), name.split()[0].lower() in KNOWN
        same = defaultdict(list)  # payments of the same amount, such as two different plans at one company
        for when, amount, _ in sorted(all_):
            same[next((other for other in same if abs(other - amount) <= other * 0.03), amount)].append(when)
        # A phone bill is different each time, so there the days say more than the amounts
        changes = len(same) > 3 and len(same) >= len(all_) * 0.7
        rows = [] if changes else [[amount, days, how_often(days)] for amount, days in same.items()]
        rows.sort(key=lambda row: row[1][0])
        joined = []
        for amount, days, often in rows:  # 199, 199, 249, 249 is one subscription that became more expensive
            before = joined[-1] if joined else None
            if before and before["often"] and days[0] > before["days"][-1] and how_often(
                    [before["days"][-1], days[0]]) == before["often"]:
                before.update(was=before["amount"], amount=amount, days=before["days"] + days)
            else:
                joined.append({"amount": amount, "days": days, "often": often, "was": None})
        # Two payments can fit by chance, such as for groceries. So a company that we don't know needs three, or two
        # that are all it ever got
        good = [row for row in joined if row["often"] and (
            automatic or known or len(row["days"]) * 3 >= len(all_) and len(row["days"]) >= (2 if len(all_) == 2 else 3))]
        everything = sorted(when for when, _, _ in all_)
        # Such as a phone bill, which is never the same. Food orders are not, so their days or prices give them away
        steady = len(everything) >= 4 and how_often(everything) != "weekly" and max(same) <= min(same) * 2.5
        if not good and how_often(everything) and (automatic or known or steady):
            good = [{"amount": sorted(all_)[-1][1], "days": everything, "often": how_often(everything), "was": None, "changes": True}]
        if not good and (known or automatic) and len(everything) == 1:
            good = [{"amount": sorted(all_)[-1][1], "days": everything, "often": "monthly", "was": None, "once": True}]
        for row in good:
            _, _, (_, most) = OFTEN[row["often"]]
            if (last_day - row["days"][-1]).days > most * 1.4:
                continue  # they stopped it already
            found.append(make(name, row["amount"], row["often"], last=row["days"][-1], was=row["was"],
                              sure=not row.get("once"), today=today) | {"changes": row.get("changes", False)})
    return sorted(found, key=lambda sub: sub["next"] or "9999")


# ---------------------------------------------------------------- one subscription
def make(name, amount, often, last=None, due=None, was=None, sure=True, money="₹", today=None):
    """last is the day of a payment that we saw, and due the day of the next one, if they told us."""
    day = due or (after(last, often, today or now()) if last else None)
    return {"id": uuid.uuid4().hex, "name": name[:40], "amount": amount, "money": money, "often": often,
            "next": day.date().isoformat() if day else None, "was": was, "sure": sure, "changes": False, "leaving": False}


def after(last, often, today):
    """The first payment day from today on, counted from an earlier one. The 31st becomes the 30th where it must."""
    day, step = last, 0
    while day.date() < today.date():
        step += 1
        if often == "weekly":
            day = last + timedelta(days=7 * step)
        else:
            months = last.year * 12 + last.month - 1 + MONTHS[often] * step
            first = last.replace(year=months // 12, month=months % 12 + 1, day=1)
            longest = (first + timedelta(days=31)).replace(day=1) - timedelta(days=1)
            day = first.replace(day=min(last.day, longest.day))
    return day


def roll_on(subs, today=None):
    """A payment day that has passed becomes the next one."""
    today = today or now()
    return [{**sub, "next": after(datetime.fromisoformat(sub["next"]), sub["often"], today).date().isoformat()}
            if sub["next"] else sub for sub in subs]


def add(old, new):
    """Put new ones in the list. One that is there already gets the new price and day."""
    subs = [dict(sub) for sub in old]
    for sub in new:
        same = [one for one in subs if one["name"].lower() == sub["name"].lower()] or [
            one for one in subs if get_close_matches(sub["name"].lower(), [one["name"].lower()], cutoff=0.85)]
        # The same company can have two plans, so then the price or the rhythm says which one it is
        match = next((one for one in same if one["amount"] == sub["amount"] and one["often"] == sub["often"]), None) or (
            same[0] if len(same) == 1 and sum(one["name"] == sub["name"] for one in new) == 1 else None)
        if not match:
            subs.append(sub)
            continue
        if sub["amount"] and match["amount"] and sub["amount"] > match["amount"] and sub["often"] == match["often"] and not sub["changes"]:
            match["was"] = match["amount"]
        match.update({key: sub[key] for key in ("amount", "money", "often", "next") if sub[key]}, sure=match["sure"] or sub["sure"])
    return sorted(subs, key=lambda sub: sub["next"] or "9999")


def a_year(sub):
    return (sub["amount"] or 0) * OFTEN[sub["often"]][1]


def price(amount, money="₹"):
    """₹1,24,900 or $9.99, with the commas where people in India put them."""
    whole, _, rest = f"{amount:.2f}".partition(".")
    if money == "₹" and len(whole) > 3:
        whole = re.sub(r"(?<=\d)(?=(\d\d)+$)", ",", whole[:-3]) + "," + whole[-3:]
    elif money != "₹":
        whole = f"{int(whole):,}"
    return f"{money}{whole}" + (f".{rest}" if rest != "00" else "")


def total(subs, times=1):
    """What all of them cost in a year, or in a month with times=12. Other money is not added up with rupees."""
    sums = defaultdict(float)
    for sub in subs:
        sums[sub["money"]] += a_year(sub) / times
    return " + ".join(price(round(amount), money) for money, amount in sorted(sums.items(), key=lambda one: one[0] != "₹") if amount)


def warnings(subs):
    """What to be reminded of, two days before each payment, in the shape of a schedule."""
    found = []
    for sub in subs:
        if sub["next"]:
            day = datetime.fromisoformat(sub["next"])
            cost = f", {price(sub['amount'], sub['money'])}" if sub["amount"] else ""
            found.append({"start": (day - timedelta(days=WARN)).replace(hour=9).isoformat(), "often": sub["often"],
                          "what": f"{sub['name']} renews on {day.day} {day:%B}{cost}"})
    return found


def for_calendar(subs):
    """The warnings as (when, repeat, what). A calendar knows weeks, months and years, but not every 3 months."""
    events = []
    for sub, warning in zip([sub for sub in subs if sub["next"]], warnings(subs)):
        when, what = datetime.fromisoformat(warning["start"]), f"{sub['name']} renews in {WARN} days"
        if sub["often"] in ("weekly", "monthly", "yearly"):
            events.append((when, sub["often"], what))
        else:
            for _ in range(4):
                events.append((when, "once", what))
                when = after(when, sub["often"], when + timedelta(days=1))
    return events


# ---------------------------------------------------------------- what they say, and receipts
LINE = ("1. The name of the service or company, in at most 4 words.\n"
        "2. What it costs each time, as a number, or none.\n"
        "3. The money: INR, USD, EUR or GBP. It is INR, unless there is another sign or word.\n"
        "4. weekly, monthly, quarterly, halfyearly or yearly.\n"
        "5. The next day of payment, or the day of the month, such as 5, 12 March or 12 March 2027, or none.\n")
SIGNS = {"INR": "₹", "USD": "$", "EUR": "€", "GBP": "£"}


def read_answer(answer, source, today):
    """Turn the model's lines into subscriptions. A price or a day that they didn't say is made up, so leave it out."""
    found, known = [], {number(one) for one in re.findall(r"\d[\d,]*(?:\.\d+)?", source)}
    for line in everyday.clean_lines(answer):
        cells = [cell.strip() for cell in line.split("|")]
        if len(cells) != 5 or not cells[0] or cells[3].lower() not in OFTEN:
            continue
        cost, day = number(cells[1]) if number(cells[1]) in known else None, everyday.english_day(cells[4])
        due = everyday.find_day(day, today, 9, 0) if all(float(one) in known for one in re.findall(r"\d+", day)) else None
        found.append(make(cells[0].strip(" ."), cost or None, cells[3].lower(), money=SIGNS.get(cells[2].upper(), "₹"), due=due))
    return found[:12]


def from_words(said, today=None):
    """What they typed or said themselves, such as "Netflix 199 every month on the 5th"."""
    today = today or now()
    if MOCK or budget.used_up():
        return read_answer("Netflix | 199 | INR | monthly | 5" if "netflix" in said.lower() else "", said, today)
    answer = everyday.ask(
        "Write down each subscription or payment that comes back, one line for each, always with five parts. These "
        "examples show what someone says, and the lines:\n"
        "the swimming pool takes 870 on the 23rd, every month = Swimming pool | 870 | INR | monthly | 23\n"
        "I pay 43 dollars a year for my beehive, next in June on the 9th = Beehive | 43 | USD | yearly | 9 June\n"
        "I bought shoes for 2000 = NONE\n\n" + LINE +
        "Leave out what they pay only once, and what they stopped. Write only the lines, or NONE.", said,
        max_words=150, language="English")
    copied = re.compile(r"swimming|beehive", re.I)  # it sometimes writes our examples down too
    return [sub for sub in read_answer(answer, said, today) if not copied.search(sub["name"]) or copied.search(said)]


def to_cancel(text, mine):
    """The ones that they want to get rid of, from "I want to cancel the gym"."""
    if not re.search(r"(?i)\b(cancel|stop|end|quit|get rid|unsubscribe|band kar\w*|hata\w*)\b|बंद|रद्द|हटा|ரத்து|বাতিল|రద్దు", text):
        return []
    return [one for one in mine if not one["leaving"] and re.search(rf"(?i)\b{re.escape(one['name'].split()[0])}", text)]


def which_gone(said, subs):
    """The ones that they say they cancelled. Prism must be sure, because it would vanish from the list."""
    if MOCK or budget.used_up():
        return [sub for sub in subs if "cancelled" in said.lower() and sub["name"].lower() in said.lower()]
    if not subs or coach.pick("What does this person say about a payment or a subscription?", said[:1500], {
            "stopped": "They already stopped, cancelled, closed, ended or left it, in any language",
            "other": "Anything else: they want to stop it later, ask something, or name a price, a day or a new one",
            }, sure=0.8) != "stopped":
        return []
    answers = coach.pick_each([f'Do they name "{sub["name"]}" here?' for sub in subs], f"They say: {said[:1500]}", {
        "named": "Yes, by its name or what it is, in any language or spelling, or they say all of them",
        "no": "No, they name something else or nothing"})
    return [sub for sub, answer in zip(subs, answers or []) if answer == "named"]


def from_mails(mails, today=None):
    """Receipts and renewals from Gmail. Only the sentences about money of the newest mail of each sender are read."""
    from concurrent.futures import ThreadPoolExecutor
    today, newest = today or now(), {}
    for mail in sorted(mails, key=lambda one: one["when"], reverse=True):
        newest.setdefault(mail["who"].lower(), mail)
    with ThreadPoolExecutor(5) as pool:
        found = list(pool.map(lambda mail: from_one_mail(mail, today), list(newest.values())[:25]))
    return add([], [sub for sub in found if sub])


def from_one_mail(mail, today):
    words = f"{mail['subject']}. {mail['text']}"
    about_money = [part for part in re.split(r"(?<=[.!?])\s+|\s{2,}|\n", words)
                   if re.search(r"\d", part) or re.search(r"renew|subscri|plan|cancel|trial|billed|charged|month|year|annual", part, re.I)]
    short = everyday.in_plain_words(f"From {mail['who']}, {mail['when'].day} {mail['when']:%B %Y}. " + " ".join(about_money)[:700])
    if MOCK or budget.used_up():
        return next(iter(read_answer("Spotify | 119 | INR | monthly | none" if "spotify" in short.lower() else "", short, today)), None)
    answer = everyday.ask(
        "Is this mail about a subscription that I pay for again and again? Then write one line with five parts, "
        "and a | between them, such as:\nSwimming pool | 870 | INR | monthly | 23 March 2027\n" + LINE +
        "If it is about something I bought once, an advert, an offer, a delivery, a free plan, or a subscription that "
        "has ended, write only NONE.", "What do I pay for here?", short, max_words=40, language="English")
    sub = next(iter(read_answer(answer, short, today)), None)
    if not sub or not sub["amount"]:
        return None
    checked = coach.pick("What does this mail show?", short, {
        "active": "This person pays for a subscription, membership, plan or policy that renews by itself or is paid regularly",
        "other": "A single purchase, a bill for one time, an advert or offer, a free trial that they didn't pay for, a "
                 "cancelled subscription, or money that they receive"}, sure=0.6)
    if checked != "active":
        return None
    if not sub["next"]:  # count from the day of the receipt
        sub["next"] = after(mail["when"], sub["often"], today).date().isoformat()
    return sub
