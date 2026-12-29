"""What the app learns about you, so that it can fit in better. You can see all of it, and delete it.

It only keeps what you said yourself, in plain sentences. Prism refuses anything private, such as
health, religion, politics or passwords. Your habits are counted by Python, not guessed."""
import re
from collections import Counter

import budget
import coach
import everyday
from voice import MOCK

MOST = 40  # facts
# From the examples in learn(). After a short sentence, the model sometimes copies one of them
COPIED = {"You work until 5": "5", "Your sister is called Tara": "tara", "You don't like phone calls": "call"}
# Never kept, whatever the model says: what is over soon, and the death of someone
SOON_OVER = re.compile(r"(?i)\b(today|tomorrow|have to|need to|must|left to|haven't|not started|not yet|anymore|any more|died|dead|death|"
                       r"passed away|funeral|lost your|keep putting|keep forgetting)\b|\bon (mon|tues|wednes|thurs|fri|satur|sun)day\b|read aloud")
EMPTY = {"facts": [], "done": {}, "moved": {}}


def learn(said):
    """Lasting facts about them in what they just said. Most of the time there are none."""
    if MOCK or budget.used_up():
        if said.startswith("My goal: "):
            return [f"Your goal: {said[9:].strip(' .')}"]
        return ["You work until 6 on weekdays"] if "until 6" in said else []
    answer = everyday.ask(
        "Write down lasting facts about me that would help an assistant next month too, one line for each, "
        "speaking to me as you. These examples show what someone says, and the lines:\n"
        "I work till 5 so only evenings, and my sister Tara needs a gift = You work until 5\nYour sister is "
        "called Tara\n"
        "I hate phone calls, can you write to the bank = You don't like phone calls\n"
        "my report is due on Friday = NONE, because that is over next week\n"
        "my head hurts today = NONE\n\n"
        "Good facts are who the people around me are, my work or studies, when I am usually free, what I "
        "like or dislike, and what I want to reach. Never a task, a bill, a deadline, a mood, money, trouble with the "
        "law or a guess. Write "
        "only the lines, in English, or NONE.", said, max_words=60)
    answer = re.sub(r"(?<=[.!]) +(?=You)", "\n", answer)  # sometimes two facts share a line
    lines = [line for line in everyday.clean_lines(answer) if line.lower().startswith(("you ", "your "))
             and not SOON_OVER.search(line)
             and COPIED.get(line.strip(" ."), "") in said.lower()][:4]
    answers = lines and coach.pick_each(
        [f'Is this a good thing to remember about them: "{line}"' for line in lines], f"They said: {said[:3000]}", {
            "keep": "Yes: they said it themselves, and it will still be true next month",
            "private": "It is about health, illness, religion, caste, politics, sexuality, a crime, a password, "
                       "or how much money they have",
            "drop": "It is a guess, a task, a deadline or a mood, or they didn't say it",
        }, 0.6)
    kept = [line for line, answer in zip(lines, answers or []) if answer == "keep"]
    # Asked on its own, Prism finds private or short-lived things that it lets through above
    private = kept and coach.pick_each([f'Would someone be hurt or ashamed if a stranger read this: "{line}"?'
                                        for line in kept], "An app keeps short facts about a person.", {
        "yes": "Yes: it is about their health, body, religion, caste, politics, love life, a crime, an arrest, a "
               "password, debt, salary, savings or being poor",
        "soon": "It is a task, a bill, a date, something broken, how much of something is left or not started, something "
                "that they want made or done now, or anything else that is over in a few weeks",
        "no": "No: it is about their family, friends, job, studies, hobbies, plans, food or free hours"}, 0.6)
    return [line.strip(" .") for line, answer in zip(kept, private or []) if answer == "no"]


def add(me, facts):
    """New facts go to the end. One that says nearly the same as an old one replaces it."""
    from difflib import SequenceMatcher
    old = [fact for fact in me["facts"]
           if not any(SequenceMatcher(None, fact.lower(), new.lower()).ratio() > 0.8 for new in facts)]
    return {**me, "facts": (old + facts)[-MOST:]}


def count(me, what, key):
    """Count when things get done, and which kinds get put off."""
    return {**me, what: dict(Counter(me[what]) + Counter({key: 1}))}


def part_of_day(when):
    return "morning" if when.hour < 12 else "afternoon" if when.hour < 17 else "evening"


HOURS = {"morning": (9, 12), "afternoon": (12, 17), "evening": (17, 21)}
KINDS = {"call": "phone calls", "message": "writing messages", "make": "preparing things", "do": "getting going"}


def best_time(me):
    """The part of the day in which they finish most, once there is enough to go by."""
    total = sum(me["done"].values())
    if total < 6:
        return None
    part, times = max(me["done"].items(), key=lambda item: item[1])
    return part if times / total >= 0.6 else None


def habits(me):
    lines = [f"You get most done in the {best_time(me)}"] if best_time(me) else []
    return lines + [f"You often put off {KINDS[kind]}" for kind, times in me["moved"].items()
                    if times >= 3 and kind in KINDS]


def portrait(me, language=None):
    """A few warm words about who they are, made only from the facts and habits."""
    known = me["facts"] + habits(me)
    if len(known) < 3:
        return "I'm still getting to know you. I learn a little each time you tell me something."
    if MOCK or budget.used_up():
        return "You have a full life, and you finish more than you think."
    paper = "\n".join(known)
    answer = everyday.ask("In at most 40 words, tell me kindly who I am, from these facts about me. Speak to me "
                          "as you. Say only what is in them, with no advice and no guesses about why.",
                          paper, max_words=40, language=language)
    return everyday.keep_true([answer], paper)[0] or "Here is what I know about you."
