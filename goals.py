"""The next small step for each thing that you want to reach. A goal is a fact that starts with "You want", see about_you.py.

Each goal gets a path once: a few small steps in the right order, from the same place as the plans in fixer.py. After that
the app always suggests the next step on it, which costs nothing. It only goes into your day when you ask for that."""
import re
from concurrent.futures import ThreadPoolExecutor

import budget
import coach
import fixer
from voice import MOCK

MOST = 4  # goals, so that the page stays short
A_GOAL = re.compile(r"you (want|hope|plan|wish|dream|would like|are trying|are learning)\b|you'd like\b|"
                    r"your (goal|dream|aim|wish)\b", re.I)


def find(me):
    return [fact for fact in me["facts"] if A_GOAL.match(fact)][-MOST:]


def make_path(goal, done=()):
    """The steps that lead to the goal, in the shape that fixer.make_schedule() needs."""
    if MOCK or budget.used_up():
        steps = fixer.read_parts("Write down what you have so far | make | 20 | none\nAsk someone who has done it | "
                                 "message | 10 | none\nTry the first small piece | do | 30 | none")
    else:
        wish = re.sub(r"\byour\b", "my", re.sub(r"(?i)^you\b", "I", goal))
        wish += ". I want small steps of 10 to 30 minutes, for one person, without paying for anything."
        if done:
            wish += f" I did these already, so start after them: {'; '.join(done)}."
        steps = [step for step in fixer.split_one(wish, "", "") if step["what"] not in (wish[:60], *done)]
        good = steps and coach.pick_each([f'Is this a good step for the goal: "{step["what"]}"?' for step in steps],
                                         f"The goal: {goal}", {
            "yes": "Yes: it helps with this goal, and it is safe to do alone",
            "no": "No: it is about something else, could hurt someone, or needs a doctor or a lot of money"}, 0.6)
        steps = [step for step, answer in zip(steps, good or ["yes"] * len(steps)) if answer != "no"]
    return [{**step, "about": goal, "day": "none", "minutes": min(30, step["minutes"])} for step in steps]


def fill(me, mine):
    """Make a path for each goal that has none left, all at the same time. Paths of old goals are forgotten."""
    paths = {goal: me.get("paths", {}).get(goal) or [] for goal in mine}
    empty = [goal for goal in mine if not paths[goal]]
    with ThreadPoolExecutor(MOST) as pool:
        new = pool.map(lambda goal: make_path(goal, me.get("steps", {}).get(goal, [])), empty)
        paths.update(zip(empty, new))
    return {**me, "paths": paths}


def later(me):
    """They want other suggestions, so the first step of each path goes to its end."""
    return {**me, "paths": {goal: path[1:] + path[:1] for goal, path in me["paths"].items()}}


def take(me, step):
    """It is in their day now, so take it off the path."""
    paths = {goal: [other for other in path if other != step] for goal, path in me["paths"].items()}
    return {**me, "paths": paths}


def remember(me, part):
    """Keep what they did for a goal. When its path is finished, the next one starts after this."""
    done = me.get("steps", {})
    return {**me, "steps": {**done, part["goal"]: [*done.get(part["goal"], []), part["what"]][-8:]}}
