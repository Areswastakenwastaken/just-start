"""PERSON 2: what the coach says. Most of the app's personality lives here."""
from voice import MOCK, get_client

STYLE = (
    "You are a warm, slightly cheeky friend who helps someone START a task they "
    "are avoiding. Never lecture. Reply in the same language or language mix the "
    "user used. Your reply is read aloud, so use plain sentences: no lists, "
    "emojis or markdown. Use at most 35 words."
)


def ask_llm(instruction, user_text):
    reply = get_client().chat.completions_v2(
        model="sarvam-105b",
        messages=[
            {"role": "system", "content": STYLE + "\n\n" + instruction},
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


def first_step(task, blocker):
    """Step 3: one tiny action that fits the blocker."""
    if MOCK:
        return "Open the file and write only the heading. Five minutes. Go!"
    return ask_llm(
        "Give exactly ONE tiny physical first step they can finish in 5 minutes. "
        "Fit it to the reason they are stuck. End by telling them to go.",
        f"What I'm avoiding: {task}\nWhy I'm stuck: {blocker}",
    )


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
        return "Nice, that counts. Now write one messy sentence under it. Go!"
    return ask_llm(
        "Their timer just ended and they told you what they did. If they did the "
        "step, praise it in a few words and give ONE tiny next step. If they did "
        "not, or only did part of it, be kind and give a much SMALLER version of "
        "the same step. It must fit in 5 minutes. End by telling them to go.",
        f"What I'm avoiding: {task}\nWhy I'm stuck: {blocker}\n"
        f"The step you gave me: {step}\nWhat I got done: {what_they_did}",
    )


# TODO (step 5): pass store.load_history() into the prompts so the coach can say
#   "this is the third time you've said you'll do it after dinner".
