"""PERSON 2: what the coach says. Most of the app's personality lives here."""
from voice import MOCK, get_client

STYLE = (
    "You are a warm, slightly cheeky friend who helps someone START a task they "
    "are avoiding. Never lecture. Reply in the same language or language mix the "
    "user used. Your reply is read aloud, so use plain sentences: no lists, "
    "emojis, markdown or blanks in brackets."
)

# Added whenever the coach gives a step, so it helps as well as pushes
TIP = (
    " Also give ONE practical tip that makes this exact step easier: a concrete "
    "example, a starting phrase or a simple method for this kind of task. Never "
    "give generic advice like 'stay focused' or 'put your phone away', and do not "
    "invent facts about their task."
)


def ask_llm(instruction, user_text, max_words=35):
    reply = get_client().chat.completions_v2(
        model="sarvam-105b",
        messages=[
            {"role": "system", "content":
                f"{STYLE} Use at most {max_words} words.\n\n{instruction}"},
            {"role": "user", "content": user_text},
        ],
        reasoning_effort="low",
        max_tokens=8192,  # hidden reasoning counts too; 2048 sometimes left no reply
    )
    text = reply.choices[0].message.content
    if not text:
        raise RuntimeError("The model returned an empty reply. Please try again.")
    return text.strip()


def ask_blocker(task):
    """Step 2: one question that finds out why they are stuck."""
    if MOCK:
        return "Is it too big, unclear, boring, or are you worried it won't be good?"
    return ask_llm(
        "Ask exactly ONE short question to find out why they are stuck: is the "
        "task too big, unclear, boring, or are they afraid of doing it badly? "
        "Do not give advice yet.",
        f"What I'm avoiding: {task}",
    )


def find_repeat(blocker, past_excuses):
    """Step 5: return the past excuse that means the same thing, or None."""
    if not past_excuses:
        return None
    if MOCK:
        return blocker if blocker in past_excuses else None
    # Prism picks one option and does not write text. "new" means no match.
    options = {"new": "A different reason that is not in this list"}
    for number, excuse in enumerate(past_excuses):
        options[f"past_{number}"] = f"The same reason as: {excuse}"
    try:
        result = get_client().decisions.create(
            model="sarvam-prism",
            state=f"Why I am not starting my task: {blocker}",
            questions={"match": {
                "type": "choice",
                "instructions": "Which past reason means the same as this one? The "
                                "wording or language may differ.",
                "criteria": options,
            }},
        )
    except Exception as error:
        # Excuse memory is a bonus, so the app carries on without it.
        print("Could not compare excuses:", error)
        return None
    answer = result.answers["match"]
    choice = answer.choice
    # Only count it when Prism is at least 80% sure, so we don't accuse them wrongly
    if choice == "new" or answer.probabilities[choice] < 0.8:
        return None
    return past_excuses[int(choice.removeprefix("past_"))]


def first_step(task, blocker, times=1):
    """Step 3: one tiny action and a tip. Teases them from the third repeat."""
    if MOCK:
        tease = f"That's excuse number {times} of the same kind! " if times >= 3 else ""
        return tease + ("Open the file and write only the heading. Tip: copy the "
                        "title from your lab manual. Five minutes. Go!")
    instruction = (
        "Give exactly ONE tiny physical first step they can finish in 5 minutes. "
        "Fit it to the reason they are stuck. End by telling them to go." + TIP
    )
    if times >= 3:
        instruction += (
            f" They have now given this same excuse {times} times. Start by teasing "
            f"them kindly about it: say the number {times} and name the excuse."
        )
    return ask_llm(instruction, f"What I'm avoiding: {task}\nWhy I'm stuck: {blocker}",
                   max_words=60)


def ask_progress(task, step):
    """Step 4a: when the timer ends, ask what they got done."""
    simple_question = "Time's up! What did you get done?"
    if MOCK:
        return simple_question
    try:
        return ask_llm(
            "Their timer just ended. Ask exactly ONE short, friendly question to "
            "find out what they got done. Do not assume they did it, and do not "
            "give a next step yet.",
            f"What I'm avoiding: {task}\nThe step you gave me: {step}",
        )
    except Exception as error:
        # Without a question the user would be stuck, so use the simple one.
        print("Could not write a check-in question:", error)
        return simple_question


def check_in(task, blocker, step, what_they_did):
    """Step 4b: give the next step, or shrink the last one if they didn't do it."""
    if MOCK:
        return ("Nice, that counts. Now write one messy sentence under it. Tip: "
                "start with 'The aim of this experiment is'. Go!")
    return ask_llm(
        "Their timer just ended and they told you what they did. If they did the "
        "step, praise it in a few words and give ONE tiny next step. If they did "
        "not, or only did part of it, be kind and give a much SMALLER version of "
        "the same step. If they asked something or said where they got stuck, help "
        "with that first. It must fit in 5 minutes. End by telling them to go." + TIP,
        f"What I'm avoiding: {task}\nWhy I'm stuck: {blocker}\n"
        f"The step you gave me: {step}\nWhat I got done: {what_they_did}",
        max_words=60,
    )
