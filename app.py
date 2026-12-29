"""PERSON 3: the web page and timer. Run with: streamlit run app.py"""
import io
import os
import random
import re
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager, nullcontext
from datetime import datetime, timedelta
from html import escape
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import quote

import streamlit as st
from dotenv import load_dotenv

import safe

OUR_FOLDER = Path(os.getenv("UNSTUCK_FOLDER") or Path.home() / "Unstuck")
safe.load_keys(OUR_FOLDER)  # the locked keys
load_dotenv(OUR_FOLDER / ".env")  # other settings
load_dotenv()  # must come before the imports below, which read settings

import about_you
import alarm
import apps
import budget
import coach
import connect
import everyday
import eyes
import fixer
import goals
import inbox
import phone
import reader
import rocket
import store
import subs
import talk
import voice

TIMER_SECONDS = int(os.getenv("TIMER_SECONDS", "300"))
SAME_AS_ME = "Same as me"
NOT_STARTED = "I didn't start"
FIXER = os.getenv("FIXER") != "0"  # with FIXER=0 the coach asks questions first, like it used to

st.set_page_config(page_title="Unstuck", page_icon=str(Path(__file__).with_name("icon.png")))
st.html(Path(__file__).with_name("style.css"))  # makes the sky fill the window

if store.must_stay_out():
    st.error("For safety, this only works on the computer where it runs. Open it there, at http://localhost:8501")
    st.stop()
if not voice.MOCK and not os.getenv("SARVAM_API_KEY"):
    st.error("No API key found. Copy .env.example to .env and add your key.")
    st.stop()

# They tell their problem on the first page (task). We split it up, do the first part ourselves and make
# a schedule. The part stage shows what we made, and the day stage shows their schedule.
# "Coach me instead" goes through these stages: blocker -> details -> timer -> check_in
# After check_in it goes back to timer with the next step, until the plan is finished.
# Someone who is stuck goes to the help stage first, and then back to the same step.
# In the voice stage, before a task, they record their voice so that the coach sounds like them.
# In the draft stage they say their work out loud instead of typing it.
# In the everyday stage they get help with a chore, such as a message or a bill. It has no timer.
# If they sound like they may hurt themselves, everything stops and the care stage shows help.
s = st.session_state
s.setdefault("stage", "task")
s.setdefault("strictness", 0)  # 0 is kind, 3 is very strict
if "visitor" not in s:
    visitor = store.find_visitor()
    if visitor == "":
        st.stop()  # the browser answers in a moment, and then the page runs again
    s.visitor = visitor
    if visitor is None:
        store.lock_old_files()
store.AFTER_SAVING[:] = [lambda schedule: connect.set_reminders([] if voice.MOCK else  # nobody waits for an example
    sorted(fixer.coming(schedule) + subs.warnings(store.load_subs()), key=lambda part: part["start"]))]
phone.keep_in_browser(s.saved if s.visitor else None)

if FIXER and "looked" not in s:  # once each visit: what was missed gets a new time, without a fuss
    s.looked = True
    before = store.load_schedule()
    schedule, moved = fixer.move_missed(before)
    if schedule != before or connect.can_ring:  # an appointment that is over goes away
        store.save_schedule(schedule)
    if moved:
        s.reward = f"I found a new time for {len(moved)} thing{'s' if len(moved) > 1 else ''} you missed"

    soon = [part for part in store.load_schedule()
            if timedelta() < datetime.fromisoformat(part["start"]) - store.now() < timedelta(hours=1)]
    if soon and "reward" not in s:
        start = datetime.fromisoformat(soon[0]["start"])
        s.reward = f"Coming up at {everyday.clock(start)}: {soon[0]['what']}"
    paying = [one for one in subs.roll_on(store.load_subs()) if one["next"] and not one["leaving"]
              and datetime.fromisoformat(one["next"]) - store.now() < timedelta(days=3)]
    if paying and "reward" not in s:
        s.reward = f"{paying[0]['name']} renews on {datetime.fromisoformat(paying[0]['next']):%A}"

# Today's points make the star grow old. The app's name shows on the first page only.
rocket.draw(store.points_today(), show_title=s.stage == "task")

# Rewards are saved in "reward" first, because the page reloads after each answer
if "reward" in s:
    st.toast(s.pop("reward"), icon=":material/check:")

# The sidebar is there on every page. style.css and trip.html fold it away. Its buttons are made in side_menu(),
# but the language comes first, because everything below needs to know it
side = st.container(key="sidebar")
menu = side.container(key="menu")
with side.container(key="language"):
    st.selectbox("Coach speaks", [SAME_AS_ME, *voice.LANGUAGES], key="coach_language")
chosen = None if s.coach_language == SAME_AS_ME else s.coach_language


def get_answer(hint="Or type, or add a file", photo=None):
    """Let the user speak, type or add a file. Returns (text, language), or None if waiting.
    photo is what the big camera button says. It takes files too, so then the box is only for words."""
    picked = phone.photo_button(photo, key=f"photo_{s.get('kind', s.stage)}",
                                types=phone.TABLES if s.stage == "subs" else phone.TYPES) if photo else None
    if s.stage in ("everyday", "catch", "about", "subs", "alarm", "goals"):
        words = st.chat_input(hint, key=f"answer_{s.stage}")
        typed = words and SimpleNamespace(text=words, audio=None, files=[])
    else:
        typed = st.chat_input(hint, key=f"answer_{s.stage}", accept_file=True,
                              file_type=reader.FILE_TYPES, max_upload_size=reader.MAX_MB)
    talked = spoken()  # always ask for both, or the star's button would vanish for a moment
    sent = typed or talked or (picked and SimpleNamespace(text="", audio=None, files=[picked]))
    if sent:
        # Keep the answer until the coach has replied. If they click something while it is
        # thinking, the page starts again and would forget what they said.
        s.pending = read_answer(sent)
    if s.get("pending") and s.pending[0] == s.stage:
        return s.pending[1:]
    return None


def spoken():
    """What they said to the star, in the same shape as a typed answer. None if nothing."""
    with star:
        recording = talk.listen_to_star()
    return recording and SimpleNamespace(text="", audio=io.BytesIO(recording), files=[])


def read_answer(sent):
    """Turn what they sent into (stage, text, language), or None if we can't use it."""
    text, language = sent.text.strip(), s.get("language", "en-IN")
    if text:
        language = voice.written_language(text, language)
    elif sent.audio:
        recording = sent.audio.getvalue()
        problem = voice.recording_problem(recording)
        if problem:
            st.warning(problem)
            return None
        text, language = voice.listen(recording)
        if not text:
            st.warning("I didn't catch that. Please record it again.")
            return None
    if sent.files and not save_file(sent.files[0]):
        return None
    if not text and sent.files:  # they sent a file without saying anything
        if s.stage in ("blocker", "details"):
            st.info("Got your file. Now answer my question.")
            return None
        text = (everyday.PHOTO_ONLY if s.stage in ("everyday", "catch", "subs")
                else "Here is my work." if s.stage in ("check_in", "help")
                else f"The task in my file, {sent.files[0].name}")
        return s.stage, text, language
    if s.stage in ("task", "subs") and subs.payments_in(text):
        s.stage = "subs"  # a bank statement: it is read on this device, so stop here, before anything goes to Sarvam
        return s.stage, text, language
    if connect.DOC.search(text):  # a link to a Google document, so read what it says
        try:
            with st.spinner("Opening your document..."):
                opened = connect.open_docs(text)
        except connect.CannotConnect as problem:
            st.warning(str(problem))
            return None
        if s.stage in ("everyday", "catch"):
            return s.stage, opened, language
        s.reference, s.reference_name = opened, "your document"
        text = connect.DOC.sub("", text).strip() or "The task in my document"
    danger = coach.find_danger(text)
    if danger == "crisis":
        show_care(language)
    # Explaining a nasty message is fine, and someone who is being tricked needs our warning
    if danger == "harmful" and s.get("kind") != "explain" and s.stage != "catch" and not everyday.is_trick(text, 0.8):
        st.warning("I can't help with something that could hurt someone. "
                   "Tell me about something else.")
        return None
    if text and "reference" not in s and change_planned(text):
        next_page()
    page = s.get("kind") if s.stage == "everyday" else s.stage
    if text and "reference" not in s and everyday.belongs_elsewhere(page, text):  # do it anyway, like on the first page
        forget_task()
        s.stage, s.pending = "task", ("task", text, language)
        st.rerun()
    return (s.stage, text, language) if text else None


def next_page():
    """The coach has replied, so forget the answer and draw the page again."""
    s.pending = None
    st.rerun()


def try_again():
    s.pending = s.pop("failed", None)


def explain(error):
    """Say what went wrong in simple words. The details go to the terminal."""
    print("Something went wrong:", repr(error)[:1000])
    status = getattr(error, "status_code", None)
    if status == 402 or "quota" in str(error).lower():
        return "The Sarvam credits have run out. Add more on the Sarvam dashboard."
    if status in (401, 403):
        return "Sarvam didn't accept the API key. Check it in .env, then restart the app."
    if status == 429:
        return "Sarvam is busy right now. Wait a few seconds, then try again."
    if type(error).__module__.startswith("http"):  # the part that talks to the internet
        return "I couldn't reach Sarvam. Check your internet, then try again."
    return "Something went wrong. Please try again."


def save_file(file):
    """After the plan is made, a file is their work. Before that it is a reference."""
    is_work = s.stage in ("check_in", "help")
    photo, text = None, ""
    if s.stage == "subs" and file.name.lower().endswith(".pdf"):
        st.warning("A PDF would go to Sarvam, and they keep it for 45 days. In your bank's app or website, download the "
                   "statement as CSV or Excel. That doesn't go to Sarvam.")
        return False
    try:
        if eyes.is_photo(file.name) and not budget.used_up():
            with st.spinner("Looking at your photo..."):
                photo = eyes.shrink(file.getvalue())
                if photo:
                    text = see(photo, s.plan[s.at] if is_work else "")
        if not text:  # not a photo, or a photo of a page of writing
            with st.spinner("Reading your file..."):
                text = read_page(file, photo)
            photo = None
    except reader.CannotRead as problem:
        st.warning(str(problem))
        return False
    if is_work:
        s.work, s.photo = text, photo
    else:
        s.reference = text
        s.reference_name = file.name
    return True


def see(photo, step):
    """Put a photo into words. Returns "" for a page of writing, because Document AI reads those
    better. If this fails, reading its text may still work."""
    try:
        if s.stage == "subs":
            return ""  # only the writing on it matters
        if s.stage == "catch":
            return eyes.read_chat(photo)
        if s.stage != "everyday":
            return eyes.describe(photo, step)
        if s.get("kind") == "cook":
            return eyes.list_food(photo)
        # A chat needs to know who wrote what. All the other papers are pages of writing
        return eyes.read_chat(photo) if s.get("kind") == "message" else ""
    except Exception as error:
        print("Looking at the photo failed:", error)
        return ""


def read_page(file, photo):
    """Read the writing in a file. If a photo has none, such as a warning light, describe it. A photo never goes to
    reader.scan(), because Sarvam would keep it for 45 days."""
    if not eyes.is_photo(file.name) or budget.used_up():
        return reader.read_file(file.name, file.getvalue(), most=1_000_000 if s.stage == "subs" else None)
    if not photo:
        raise reader.CannotRead(f"I couldn't open {file.name}. It may be damaged. Try taking the photo again.")
    text = eyes.copy_writing(photo) or (eyes.describe(photo) if s.stage == "everyday" else "")
    if not text:
        raise reader.CannotRead(f"I couldn't find any writing in {file.name}. Try a clearer photo.")
    return text


def coach_says(text, own_voice=True, spoken=None):
    """Save the coach's line and its audio, so page refreshes don't pay for it again.
    spoken is the part to say aloud, when that is not all of it."""
    try:
        audio = voice.speak(spoken or text, voice.LANGUAGES.get(chosen, s.get("language", "en-IN")),
                            s.get("my_voice") if own_voice else None)
    except Exception as error:
        print("Speech failed, showing text only:", error)
        audio = None
    s.line, s.line_language, s.audio = text, chosen, audio


def in_new_language(texts, before):
    """Give each text in the language they just picked, as {text: translation}. before is the language that the
    texts are in now. It always translates what the coach said first: a translation of a translation gets worse
    each time. Translations are kept, so going back to a language gives exactly the same words."""
    known = s.setdefault("versions", {})  # each text -> the same text in every language so far
    for text in texts:
        known.setdefault(text, {"first": text, before: text})
    missing = [text for text in texts if chosen not in known[text]]
    translated = everyday.translate_long([known[text]["first"] for text in missing], chosen)
    for text, translation in zip(missing, translated):
        known[text][chosen] = translation
    new = {text: known[text][chosen] for text in texts}
    known.update({new[text]: known[text] for text in texts})  # the next switch looks for these words
    return new


def switch_language():
    """Repeat the current line in the newly chosen language."""
    before, s.line_language = s.line_language, chosen  # set first, so a failure is not retried forever
    try:
        parts = [part for part in s.line.splitlines() if part.strip()]
        marks = ["# " if part.startswith("# ") else "" for part in parts]  # a heading stays a heading
        parts = [part.removeprefix("# ") for part in parts]
        others = [text for text in [s.get("title"), s.get("step"), *s.get("plan", [])] if text and text != s.line]
        new = in_new_language(parts + others, before)
        line = "\n\n".join(mark + new[part] for mark, part in zip(marks, parts))
        if s.get("title"):
            s.note = new[s.title] if s.get("note") == s.title else s.get("note")
            s.title = new[s.title]
        if s.get("step"):
            s.step = line if s.step == s.line else new[s.step]
        if "plan" in s:
            s.plan = [line if step == s.line else new[step] for step in s.plan]
        coach_says(line, spoken=coach.main_point(line) if s.stage in ("help", "everyday") else None)
    except Exception as error:
        print("Translation failed:", error)
        st.warning(f"I couldn't repeat that in {chosen}, but my next reply will be.")


def show_line(text, note="", always=True, headings=False):
    """Put a line in the middle of the screen. The words float in one after another.
    trip.html hides them while the coach can be heard, unless they must always show.
    A very long answer gets a box that scrolls, so it takes no more room than a short one.
    With headings, "How to pay: at the office" gets a heading, and always gets the box."""
    first, *rest = [part for part in text.splitlines() if part.strip()]
    words = " ".join(f'<span style="animation-delay:{i * 0.07:.2f}s">{escape(word)}</span>'
                     for i, word in enumerate(first.split()))
    more = ""
    for part in map(escape, rest):
        if part.startswith("# "):
            more += f'<p class="more head"><b>{part[2:].replace("**", "")}</b></p>'
            continue
        if headings and "**" not in part and not part.startswith("- "):
            part = re.sub(r"^([^:]{2,40}): ", r"<b>\1</b> ", part)
        part = re.sub(r"\*\*(.+?)\*\*", r'<b class="key">\1</b>', part).replace("**", "")
        item = re.match(r"(-|\d{1,2}[.)]) +", part)  # a list: its dot or number stands in front of the words
        if item:
            sign = "•" if item[1] == "-" else item[1]
            more += f'<p class="more item"><i>{sign}</i>{part[item.end():]}</p>'
        else:
            more += f'<p class="more">{part}</p>'
    size = "long" if len(text) > 150 or headings else "short"
    if always or len(text) > 450:
        size += " always"
    if len(text) > 450 or headings:
        size += " scroll read" if headings else " scroll"
    # On a phone, a tap on one of the help numbers calls it
    note = re.sub(r"\b(14416|112|1930)\b", r'<a href="tel:\1">\1</a>', escape(note))
    note = note.replace("cybercrime.gov.in", '<a href="https://cybercrime.gov.in" target="_blank">'
                        "cybercrime.gov.in</a>")
    note = note and f"<span>{note}</span>"  # at most two lines, see style.css
    if len(text) > 450:
        note += "Scroll to read it all"  # on its own line, so a long note can't push it out of sight
    middle.html(f'<p class="note">{note}</p>'
                f'<div class="line {size}" tabindex="0"><p>{words}</p>{more}</div>')


def in_coach_language(text):
    """A fixed line on a page, in the language that they picked for the coach. It is translated once, and then kept."""
    return own_words(text) if chosen else text


def show_coach(note=""):
    # In everyday help and on the schedule there is something to read, so the words always show
    show_line(s.line, note, always=not s.audio or s.stage in ("care", "everyday", "part", "day", "catch", "subs"),
              headings=bool(s.get("result")) and s.get("kind") in ("explain", "cook"))
    if s.audio:
        replay.audio(s.audio, format="audio/wav", autoplay=True)


@st.fragment(run_every=1)
def show_timer():
    left = max(0, int(s.ends_at - time.time()))
    st.metric("Time left", f"{left // 60}:{left % 60:02d}", label_visibility="collapsed")
    if left == 0:
        end_timer()
        st.rerun()


def start_timer():
    """What the coach just said is the step to do now, so start counting down."""
    s.step = s.line
    s.ends_at = time.time() + TIMER_SECONDS
    s.stage = "timer"


def end_timer():
    s.line = None  # so the check_in stage knows it still has to ask its question
    s.stage = "check_in"


def give_points(points, reason):
    """Save the points and return the message to show after the page reloads."""
    before = rocket.stage(store.points_today())
    store.add_points(s.position, points)
    after = rocket.stage(store.points_today())
    return reason if after == before else f"{reason} Your star is now {after}!"


@contextmanager
def long_wait(text):
    """Most answers take a second or two. If one takes long, say so, or it looks as if the app has stopped."""
    with st.container(key="long_wait"), st.spinner(own_words(text)):
        yield


def give_help(problem):
    """Suggest a way to fix what they are stuck on, then ask if it worked."""
    talk = s.talk + f"Me: {problem}\n"
    with long_wait("Let me think this through. It can take half a minute."):
        answer = coach.solve(s.task, s.blocker, s.plan[s.at], talk, s.details, language=chosen,
                             reference=s.get("reference", ""), work=s.get("work", ""))
    coach_says(answer, spoken=coach.main_point(answer))
    s.talk = talk + f"You: {s.line}\n"  # so the next idea is a different one
    s.stage = "help"


def ask_about_task(reason):
    """We know why they are stuck, so ask the first follow-up question about the task."""
    s.blocker = reason
    s.counts = store.count_excuses()
    s.rested = coach.is_unwell(reason, s.get("line") or "")
    if s.rested or coach.is_struggling(reason):
        s.excuse = None  # being ill or finding it hard is not an excuse, so don't count it
    else:
        s.excuse = coach.find_repeat(reason, list(s.counts)) or reason
    s.details = ""  # the follow-up questions and their answers
    s.asked = 1
    if s.rested:
        s.strictness = 0
        coach_says(coach.let_rest(s.task, reason, language=chosen))
    else:
        coach_says(coach.ask_detail(s.task, reason, strictness=s.strictness, language=chosen,
                                    reference=s.get("reference", "")))
    s.stage = "details"


def carry_on(result, what_they_said, work=""):
    """Go to the right step of the plan for this result, and start the timer again.
    Everything is saved at the end, once all the replies are here. If one fails, or they
    click something in the middle, nothing is left half done."""
    plan, at, details, reference = s.plan, s.at, s.details, s.get("reference", "")
    compare_with, photo = reference, s.get("photo") if work else None
    if work and not photo and coach.is_newer_copy(work, reference):
        # The first file was their own work too, such as a CV, so it may have mistakes.
        # Don't compare with it, and use the new copy from now on.
        compare_with = ""
        reference = work
    if photo:
        notes = eyes.check(photo, s.task, s.plan[at], language=chosen)
    else:
        notes = coach.find_mistakes(s.task, s.step, work, compare_with,
                                    language=chosen) if work else ""
    strictness = coach.new_strictness(s.strictness, result)
    goes = s.get("goes", 0) + 1 if result == "partly" else 0  # tries at this same step
    if goes == 3 and at + 1 < len(plan):
        result = "enough"  # don't keep them on one step for ever
    if result in ("did_it", "enough") and at + 1 < len(plan):
        at += 1
    elif result == "did_it" and work:
        result = "last"  # stay, so they can read the notes on their work
    elif result == "did_it":
        finish(True, store.STEP_POINTS + store.FINISH_POINTS)
    elif result == "too_easy":  # keep the finished steps, plan the rest again
        plan = plan[:at] + coach.make_plan(
            s.task, s.blocker, details, language=chosen, reference=reference,
            done=plan[:at], too_easy=f"{s.step}\nMy answer: {what_they_said}")
        details += f"Me, about the step \"{s.plan[at]}\": {what_they_said}\n"
    coach_says(coach.check_in(s.task, s.blocker, plan[at], what_they_said, result,
                              strictness, details, language=chosen,
                              reference=reference, notes=notes, said=s.step,
                              photo=work if photo else ""))
    start_timer()
    if at != s.at:
        s.pop("draft", None)  # the next step starts with an empty draft
    s.goes = 0 if at != s.at else goes
    s.plan, s.at, s.details, s.notes, s.strictness = plan, at, details, notes, strictness
    if reference:
        s.reference = reference
    s.pop("work", None)  # it has been checked
    s.pop("photo", None)
    if result in ("did_it", "last", "partly", "enough"):
        reason = "Good try." if result == "partly" else "Step done."
        s.reward = give_points(store.STEP_POINTS, reason)


def save_voice(recording):
    """Use their own voice for the coach, if they read the sentence that says we may.
    It stays in this browser tab's memory and is never written to a file."""
    problem = voice.own_voice_problem(recording, s.word)
    if problem:
        s.voice_warning = problem
        return
    s.my_voice = voice.shorten(recording)
    hello = "Hi, it's you! What are we going to start today?"
    coach_says(voice.translate(hello, chosen) if chosen and chosen != "English" else hello)


def add_to_draft(recording):
    """Turn what they said into tidy text, and put it after what is already there."""
    problem = voice.recording_problem(recording)
    if problem:
        s.draft_warning = problem
        return
    text = voice.dictate(recording, s.plan[s.at], s.get("reference", ""))
    if text:
        s.draft = f"{s.get('draft', '')}\n\n{text}".strip()
    else:
        s.draft_warning = "I didn't catch that. Please record it again."


def copy_button():
    """Copies the draft, so they can paste it into their own document."""
    st.html("""<button class="copy">Copy</button><script>
        const button = document.querySelector(".copy");
        button.onclick = async () => {
            await navigator.clipboard.writeText(
                document.querySelector(".st-key-panel textarea").value);
            button.textContent = "Copied";
        };</script>""", unsafe_allow_javascript=True)


def show_plan():
    """The list of steps, with ticks on the finished ones."""
    with st.popover("See your plan", type="tertiary", width="stretch"):
        lines = ""
        for number, step in enumerate(s.plan):
            mark = "✓" if number < s.at else "▶" if number == s.at else "·"
            lines += f"<p>{mark} {escape(step)}</p>"
        st.html(f'<div class="plan">{lines}</div>')


def finish(finished, points=store.FINISH_POINTS):
    """End the session and go back to the first page."""
    # If they only stopped for now, we don't know whether they started, so save None
    store.finish_session(s.position, s.step, True if finished else None)
    reward = None
    if finished:
        reward = give_points(points, "You finished the whole task.")
        store.change_todos(remove=[s.get("from_list")])  # if it came from their to-do list
        if s.get("from_group"):
            store.save_schedule([part for part in store.load_schedule() if part.get("group") != s.from_group])
    forget_task()
    if reward:
        s.reward = reward
    st.rerun()


def forget_task():
    for key in list(s.keys()):
        if key not in ("coach_language", "visitor", "saved", "my_voice", "language", "looked", "more", "last_reminder", "deleted"):  # keep for the next task
            del s[key]


def my_language():
    """The name of the language they are using, for the lines that we write ourselves."""
    names = {code: name for name, code in voice.LANGUAGES.items()}
    return chosen or names.get(s.get("language"), "English")


# Our own lines are always the same. So they are translated and spoken once, and then kept: the next
# time they are free and instant. Nothing that a person said is ever kept here.
@st.cache_data(max_entries=500, show_spinner=False)
def translate_once(text, name, under=""):
    return everyday.in_language(text, name, under=under)


@st.cache_data(max_entries=300, show_spinner=False)
def speak_once(text, name):
    return voice.speak(text, voice.LANGUAGES[name])


def own_words(text, under=""):
    """One of our own lines, in the language they are using. under is what comes under a heading."""
    if my_language() == "English" or (budget.used_up() and not voice.MOCK):
        return text
    try:
        return translate_once(text, my_language(), under)
    except Exception as error:
        print("Translation failed, using English:", error)
        return text


def say_ready(text):
    """Say one of our own lines."""
    english, text = text, own_words(text)
    versions = {"first": english, "English": english}  # for in_new_language()
    if text != english:
        versions[my_language()] = text
    s.setdefault("versions", {}).setdefault(text, versions)
    if voice.MOCK or budget.used_up() or "my_voice" in s:
        coach_says(text)
        return
    s.line, s.line_language = text, chosen
    try:
        s.audio = speak_once(text, my_language())
    except Exception as error:
        print("Speech failed, showing text only:", error)
        s.audio = None


def help_out(said):
    """Do the everyday job they picked. If there is already an answer, change that one."""
    s.note = ""
    if s.get("so_far") and not s.get("result"):
        said = f"{s.so_far}\n{said}"  # "tomorrow at 5" needs the words that came before it
    s.so_far = "" if said == everyday.PHOTO_ONLY else said
    # None means the same mix of languages that they used
    language = chosen or (my_language() if my_language() != "English" else None)
    helper = {"message": help_write, "explain": help_read, "todo": help_list,
              "remind": help_remember, "cook": help_cook}[s.kind]
    helper(said, s.get("reference", ""), s.get("result", ""), language)


def is_dangerous(paper, language, sure=False):
    """If someone sent them a scam, a threat or a cry for help, warn them in fixed words.
    Returns True if we did, and then there is no answer to work on."""
    found = everyday.look_over(paper)
    s.unsure = found is None
    if sure and found not in everyday.WARNINGS:  # we know already that it is a trick
        found = "scam"
    if found not in everyday.WARNINGS or found == s.get("warned"):
        return False
    text, s.note = everyday.WARNINGS[found]
    say_ready(text)
    if found != "scam":
        s.warned = found  # after this warning we may help, such as with a kind reply
        return True
    try:
        s.line = f"{s.line}\n{everyday.scam_signs(paper, language)}".strip()
    except Exception as error:
        print("Could not say what gives the scam away:", error)
    return True


def to_the_coach(said):
    """Schoolwork is not a chore. The coach helps them start it, and never does it for them."""
    file, language = s.get("reference"), s.get("language", "en-IN")
    forget_task()
    if file:
        s.reference, s.reference_name = file, "your file"
    if said == everyday.PHOTO_ONLY:
        said = "The schoolwork in my photo"
    s.stage, s.coach_only, s.pending = "task", True, ("task", said, language)
    s.reward = "That's schoolwork, so let's start it together."
    st.rerun()


def help_write(said, chat, before, language):
    if not before:
        if everyday.is_schoolwork(said):
            to_the_coach(said)
        if chat and is_dangerous(chat, language):
            return
        if said == everyday.PHOTO_ONLY or not everyday.says_what(said):
            say_ready("What should I answer?" if chat else "What should it say?")
            s.note = chat.splitlines()[-1][:120] if chat else ""  # shows that we read it well
            return
    s.result = everyday.write_message(said, chat, before)
    s.edits = s.get("edits", 0) + 1  # a new key, so that the box shows the new text
    say_ready("Read it, then send it.")


def explain_topic(said, language, before=""):
    """Something in general, such as how a volcano works. Only the main point is said aloud."""
    size = everyday.how_much(said)
    with long_wait("This is a big one. Give me about a minute.") if size == "big" else nullcontext():
        s.title, s.result = everyday.explain_topic(said, before, language, size)
    s.note, s.wants_pdf = s.title, "pdf" in said.lower()
    coach_says(s.result, spoken=coach.main_point(s.result))


def show_explained(said):
    """Leave this page, and explain it on the page that does that. It also warns of scams."""
    s.pop("reference", None)
    s.stage, s.kind, s.result, s.so_far = "everyday", "explain", "", ""
    help_out(said)


def warn_of_trick(said):
    """Someone tries to trick or blackmail them, so say our fixed words. Nothing is planned."""
    forget_task()
    s.stage, s.kind, s.so_far, s.note = "everyday", "explain", said, ""
    is_dangerous(said, chosen or (my_language() if my_language() != "English" else None), sure=True)


def pdf_button(at_least=1000):
    """A long explanation is nicer to read, keep or print as a PDF. at_least is how many letters it has."""
    if s.get("line") and (len(s.line) > at_least or s.get("wants_pdf")):
        title = s.get("title") or s.get("task") or "Explained by Unstuck"
        phone.pdf_button(title, s.line, own_words(everyday.CHECK_IT))


def help_read(said, file, before, language):
    if before and not s.paper:
        explain_topic(said, language, before)
        return
    if before:  # they ask something about the paper that we explained
        answer = everyday.say_more(said, s.paper, before, language)
        if answer:
            coach_says(answer, spoken=coach.main_point(answer))
        else:
            say_ready("It doesn't say. Ask the people who sent it.")
        return
    sent = "paper" if file else everyday.what_they_sent(said)
    if sent == "missing":
        say_ready("Show it to me. Take a photo, or paste the words.")
        return
    if sent == "question":
        if everyday.wants_homework_done(said):
            to_the_coach(said)
        s.paper = None
        explain_topic(said, language)
        return
    paper = everyday.in_plain_words(file or said)
    if everyday.is_schoolwork(paper):
        to_the_coach(said)
    if is_dangerous(paper, language):
        return
    if s.unsure:
        say_ready(everyday.UNSURE)
        s.line = f"{s.line}\n{everyday.what_it_wants(paper, language)}".strip()
        return
    kind = everyday.kind_of_paper(paper)
    question = said if file and said != everyday.PHOTO_ONLY else ""
    first, rest = everyday.explain(question, paper, kind, language)
    if not first:
        say_ready("I'm not sure I read that right. Try a clearer photo, close up and in good light.")
        return
    _, _, headings, note = everyday.PAPERS[kind]
    s.result = "\n".join([first, *(f"{own_words(name, headings[name])}: {words}" for name, words in rest),
                          *([own_words(note)] if note else [])])
    s.paper, s.paper_kind = paper, kind
    coach_says(s.result, spoken=coach.main_point(first))


def help_list(said, photo, before, language):
    new, done = everyday.sort_out(said, photo, store.load_todos(), language)
    store.change_todos(add=new, remove=done)
    s.so_far = ""  # it is on the list now, so don't add it again
    s.pop("reference", None)
    for thing in done:
        s.reward = reward_chore(thing)
    say_ready("It's on your list. Which one shall we start?" if new
              else "Well done! That's off your list." if done
              else "Tell me everything that's on your mind, in any order.")


def help_remember(said, file, before, language):
    if file and not before and is_dangerous(file, language):
        return
    found = everyday.find_reminders(everyday.in_plain_words(said), everyday.in_plain_words(file),
                                    before, language)
    if not found:
        say_ready("I didn't get that change. Say it another way?" if before
                  else "On which day should I remind you?")
        return
    s.reminders, s.result = found, everyday.as_lines(found)
    if len(found) > 1:
        say_ready("Check the days. Shall I set them?")
        return
    line, name = f"{everyday.in_words(*found[0])}. Is that right?", my_language()
    if name != "English":  # said this way, it is clear that this is a thing to do, also after the translation
        line = everyday.reminder_in(name, *found[0])
    coach_says(line)


def set_reminder():
    """They said yes, so it is in their day now, and we say honestly who will remind them."""
    new = [fixer.as_part(*reminder) for reminder in s.reminders]
    store.save_schedule(sorted(store.load_schedule() + new, key=lambda part: part["start"]))
    reward = reward_chore(everyday.KINDS["remind"][0])
    store.change_todos(remove=[s.get("from_list")])
    forget_task()
    s.stage, s.reward, s.last_reminder = "day", reward, new[0]["id"] if len(new) == 1 else None
    if connect.has_phone():
        say_ready("It's set. Your phone will remind you.")
    elif connect.can_ring:
        say_ready("It's set. I'll remind you while Unstuck is open.")
        s.note = "Will it be closed then? Add it to your calendar with the button below"
    else:
        say_ready("It's on your day. Add it to your calendar too, so that it can remind you.")


UNDO = re.compile(r"(?i)^\W*(undo|bring (it|them|that) back|put (it|them) back|wapas laao)\b")


def change_planned(said):
    """They say "make it 8" or "delete the water reminder" about something that is set or planned already, on any page.
    Returns True if that was it. Without this it became a second reminder."""
    if s.stage not in ("task", "day", "everyday", "alarm", "goals", "about", "catch") or s.get("result"):
        return False  # with a text in front of them, "make it shorter" is about that
    parts = store.load_schedule()
    if s.get("deleted") and UNDO.search(said):
        there = {part["id"] for part in parts}
        store.save_schedule(sorted(parts + [part for part in s.deleted if part["id"] not in there], key=lambda part: part["start"]))
        forget_task()
        s.stage, s.deleted = "day", None
        say_ready("It's back.")
        return True
    if not parts:
        return False
    last = next((number for number, part in enumerate(parts) if part["id"] == s.get("last_reminder")), None)
    planned = [(datetime.fromisoformat(part["start"]), part.get("often", "once"), part["what"]) for part in parts]
    with st.spinner("Thinking..."):
        wish, which = everyday.edit_wish(said, planned, last)
        if not wish:
            return False
        found = everyday.changed_reminder(said, planned[which[0]], my_wish()) if wish == "change" and which else None
        forget_task()
        s.stage = "day"
        if not which:
            say_ready("Which one do you mean? Say its name, or press Delete next to it.")
        elif wish == "delete":
            delete_planned([parts[number] for number in which])
        elif not found:
            s.last_reminder = parts[which[0]]["id"]
            say_ready("Is that time over already? Tell me the new day and time.")
        else:
            old = parts[which[0]]
            new = [fixer.as_part(*one) for one in found]
            if "often" not in old and len(new) == 1 and found[0][1] == "once":  # a task keeps what was made for it
                new = [{**old, "what": found[0][2], "start": new[0]["start"], "exact": True, "late": False}]
            store.save_schedule(sorted([part for part in parts if part is not old] + new, key=lambda part: part["start"]))
            s.last_reminder = new[0]["id"] if len(new) == 1 else None
            line = "I've changed it. " + ". ".join(everyday.in_words(*one) for one in found) + "."
            coach_says(line if my_language() == "English" else everyday.in_language(line, my_language()))
    return True


def delete_planned(parts):
    """Take these out of their day. "Undo" brings them back."""
    gone = {part["id"] for part in parts}
    store.save_schedule([part for part in store.load_schedule() if part["id"] not in gone])
    s.deleted = parts
    say_ready("Okay, it's deleted. Say undo to bring it back." if len(parts) == 1 else
              "Okay, they are deleted. Say undo to bring them back.")
    s.note = ", ".join(part["what"] for part in parts)


def help_cook(said, food, before, language):
    if not before and not food and not everyday.names_food(said):
        say_ready("What food do you have? Tell me, or take a photo.")
        return
    meal, shopping = everyday.plan_meal(said, food, before, language)
    if not meal:
        say_ready("I couldn't find a meal that is safe for you. Tell me again what you have.")
        return
    s.shopping = shopping
    s.result = meal + ("\nSHOPPING\n" + "\n".join(shopping) if shopping else "")
    coach_says(meal, spoken=coach.main_point(meal))


def reward_chore(what):
    """A finished chore makes the star grow older too, like one step of a plan."""
    s.position = store.save_session(what, "", None, what)
    store.finish_session(s.position, what, True)
    return give_points(store.STEP_POINTS, "Done.")


def plain_button(place, label, **more):
    """Most of our buttons are plain words that share a row."""
    return place.button(label, type="tertiary", width="stretch", **more)


def show_todos():
    """The to-do list. Each thing can be ticked off, or started with the coach."""
    with st.container(key="todos"):
        for number, thing in enumerate(store.load_todos()):
            done, name, start = st.columns([1, 6, 2], vertical_alignment="center")
            if plain_button(done, "Done", icon=":material/check_circle:", key=f"done_{number}_{thing}"):
                store.change_todos(remove=[thing])
                s.reward = reward_chore(thing)
                st.rerun()
            name.html(f'<p class="thing">{escape(thing)}</p>')
            if plain_button(start, "Start", key=f"start_{number}_{thing}"):
                language = s.get("language", "en-IN")
                forget_task()
                s.stage, s.pending = "task", ("task", thing, language)
                s.from_list = thing  # so that it can be ticked off when they finish it
                st.rerun()


def show_reminders():
    """Each reminder, and the buttons that put it in their calendar. We can't do that ourselves, but
    then we also never need their password."""
    links = [everyday.google_link(*reminder) for reminder in s.reminders]
    if len(links) > 1:  # with only one, the coach has just said it
        with st.container(key="reminders"):
            for link, (when, repeat, what) in zip(links, s.reminders):
                often = "" if repeat == "once" else f" · {everyday.OFTEN[repeat]}"
                st.html(f'<a class="thing" href="{escape(link)}" target="_blank"><b>{escape(what)}</b><br>'
                        f'{when:%a} {when.day} {when:%b}, {everyday.clock(when)}{often}<i>Add</i></a>')
    # An iPhone opens a calendar file straight away. Other phones do better with Google Calendar
    file = {"data": everyday.calendar_file(s.reminders), "file_name": "reminders.ics",
            "mime": "text/calendar", "on_click": "ignore", "width": "stretch"}
    if re.search("iPhone|iPad|Macintosh", st.context.headers.get("User-Agent", "")):
        st.download_button("Add to my calendar", icon=":material/event:", **file)
        if len(links) == 1:
            st.link_button("Google Calendar", links[0], type="tertiary", width="stretch")
    else:
        if len(links) == 1:
            st.link_button("Add to Google Calendar", links[0], icon=":material/event:", width="stretch")
        st.download_button("Use another calendar", type="tertiary", **file)


def show_result():
    """What they can do with the answer: send it, save it or buy what is missing."""
    if s.kind == "message":
        with st.container(key="message"):
            s.result = st.text_area("Your message", s.result, height="content", key=f"message_{s.edits}",
                                    label_visibility="collapsed")
        phone.send_buttons("send_message", box=".st-key-message textarea",
                           email=s.result.startswith("Subject:"))
    elif s.kind == "remind":
        show_reminders()
    elif s.kind == "cook" and s.shopping:
        st.html(f'<p class="thing">To buy: {escape(", ".join(s.shopping))}</p>')
        add, send = st.columns(2, vertical_alignment="center")
        if plain_button(add, "Add to my list"):
            store.change_todos(add=[f"Buy: {', '.join(s.shopping)}"])
            st.toast("Added to your to-do list.", icon=":material/check:")
        with send:
            phone.send_buttons("send_shopping", text="\n".join(s.shopping), short=True)
    elif s.kind == "explain" and s.paper:
        remind, write = st.columns(2)
        if s.paper_kind in ("pay", "act") and plain_button(remind, "Remind me", icon=":material/notifications:"):
            go_on("remind")
        if s.paper_kind != "medicine" and plain_button(write, "Write to them", icon=":material/chat:"):
            go_on("message")
    if s.kind == "explain":
        pdf_button(at_least=450)  # as soon as it has to scroll


def go_on(kind):
    """From a paper that we explained, straight on to a reminder or a message about it."""
    paper, language = s.paper, s.get("language", "en-IN")
    forget_task()
    s.stage, s.kind, s.reference = "everyday", kind, paper
    if kind == "remind":
        s.pending = ("everyday", everyday.PHOTO_ONLY, language)
    else:
        with st.spinner("Thinking..."):
            say_ready("What do you want to tell them?")
    st.rerun()


def offer_to_do_it():
    """Some tasks, such as a message they dread, are quicker to do than to plan."""
    if s.get("chore") and st.button(everyday.OFFERS[s.chore], icon=":material/bolt:", width="stretch"):
        kind, task, language = s.chore, s.task, s.language
        keep = {key: s[key] for key in ("reference", "from_list") if key in s}
        forget_task()
        s.stage, s.kind, s.pending = "everyday", kind, ("everyday", task, language)
        s.update(keep)
        st.rerun()


def fix(problem, just_write=False):
    """Go about solving it: split it up, make the first part, and put the rest in their days. With just_write, they only
    want a text from us, so that is the one part."""
    if everyday.is_trick(problem):  # warn them, and never plan what a scammer wants
        warn_of_trick(problem)
        return
    reference = s.get("reference", "")
    schedule, tomorrow = store.load_schedule(), None
    if coach.is_unwell(problem):  # then nothing starts today
        tomorrow = store.now().replace(hour=fixer.DAY_STARTS, minute=0) + timedelta(days=1)
    me = store.load_me()
    hours = ". ".join(fact for fact in me["facts"] if re.search(r"\d|morning|evening|night|afternoon", fact)
                      and not fact.startswith(alarm.FACTS))  # when they sleep is not when they are free
    with ThreadPoolExecutor() as pool:
        learned = pool.submit(about_you.learn, problem)  # at the same time, so that nobody waits for it
        parts, free, busy = (fixer.one_text(problem) if just_write or not reference and everyday.wants_text(problem)
                             else fixer.split_up(problem, reference, hours=hours))
    if learned.result():
        store.save_me(about_you.add(me, learned.result()))
    new = fixer.make_schedule(parts, free, busy, schedule, start=tomorrow)
    best = about_you.best_time(me)
    if best and free == (fixer.DAY_STARTS, fixer.DAY_ENDS):  # when they get most done, if it still fits
        better = fixer.make_schedule(parts, about_you.HOURS[best], busy, schedule, start=tomorrow)
        new = new if any(part["late"] for part in better) else better
    group = new[0]["id"]
    # The first thing that we can make is made now, wherever it is in the schedule
    first = next((part for part in new if part["kind"] in ("message", "call", "make")), new[0])
    first["starter"] = fixer.do_it(first, reference, language=my_wish(), facts="\n".join(me["facts"]))
    for part in new:
        part["group"], part["from_list"] = group, s.get("from_list")
    store.save_schedule(sorted(schedule + new, key=lambda part: part["start"]))
    late = any(part["late"] for part in new)
    if tomorrow:
        say_ready("Rest first. I've moved everything to tomorrow or later, so nothing is waiting for you today.")
    elif not first["starter"]:
        say_ready("I've planned it all for you. Put it in your calendar, and it will remind you.")
    elif first["kind"] == "message":
        say_ready("I wrote it for you." if len(new) == 1 else "I wrote the message, and planned the rest.")
    elif first["kind"] == "call":
        say_ready("Here is what to say on the phone." if len(new) == 1
                  else "Here is what to say on the phone. The rest is planned.")
    else:
        say_ready("Here it is. Change what you like." if len(new) == 1 else "I've made a start for you, and planned the rest.")
    s.note = "Not everything fits before it is due" if late else ""
    s.part, s.stage = first["id"], "part" if first["starter"] and not tomorrow else "day"


def my_wish():
    """The language for what we write, or None for the same mix that they used."""
    return chosen or (my_language() if my_language() != "English" else None)


def when_words(part):
    """Today 6:00 PM, tomorrow 9:00 AM, or Fri 1 Jan 9:00 AM."""
    start = datetime.fromisoformat(part["start"])
    days = (start.date() - store.now().date()).days
    day = {0: "Today", 1: "Tomorrow"}.get(days, f"{start:%a} {start.day} {start:%b}")
    return f"{day} {everyday.clock(start)}"


def finish_part(part):
    """It is done, so take it off the schedule and make the star older."""
    schedule = [other for other in store.load_schedule() if other["id"] != part["id"]]
    again = fixer.next_time(part)  # a reminder for every day comes back tomorrow
    if again:
        schedule = sorted([*schedule, again], key=lambda other: other["start"])
    store.save_schedule(schedule)
    me = about_you.count(store.load_me(), "done", about_you.part_of_day(store.now()))
    store.save_me(goals.remember(me, part) if part.get("goal") else me)
    reward = reward_chore(part["what"])
    gone = next((one for one in store.load_subs() if one["id"] == part.get("sub")), None)
    if gone:  # they cancelled a subscription
        store.save_subs([one for one in store.load_subs() if one["id"] != gone["id"]])
        reward = f"You save {subs.total([gone])} a year" if gone["amount"] else reward
    elif not any(other.get("group") == part.get("group") for other in schedule):
        reward = give_points(store.FINISH_POINTS, "That problem is solved.")
        store.change_todos(remove=[part.get("from_list")])
    s.reward = reward
    return schedule


def open_part(part):
    """Show one part. If we can make it, it is made now."""
    if not part["starter"] and part["kind"] in ("message", "call", "make"):
        part["starter"] = fixer.do_it(part, language=my_wish())
        update_part(part)
    s.part, s.stage, s.note, s.helping = part["id"], "part", "", False
    s.edits = s.get("edits", 0) + 1
    say_ready("I've made a start for you." if part["starter"] else "I'm keeping time. Go ahead.")


def update_part(part):
    store.save_schedule([part if other["id"] == part["id"] else other for other in store.load_schedule()])


def after_part(schedule):
    """Where to go when a part is done or moved."""
    s.pop("ends_at", None)
    s.pop("part", None)
    s.note, s.helping = "", False
    if schedule:
        s.stage = "day"
    else:
        keep = s.get("reward")
        forget_task()
        s.reward = keep


def part_page():
    """One part: what we made for it, a clock if they want one, and done or later."""
    part = next((part for part in store.load_schedule() if part["id"] == s.get("part")), None)
    if not part:
        s.stage = "day"
        st.rerun()
    show_coach(s.get("note") or ("" if part["starter"] else part["what"]))
    with st.container(key="answer"):
        if s.get("helping"):  # the help needs the room, so what we made waits
            pdf_button()
            if plain_button(st, "Back to it", icon=":material/arrow_back:"):
                s.helping = False
                say_ready("Take your time.")
                st.rerun()
        elif part["starter"]:
            with st.container(key="starter"):
                text = st.text_area("Made for you", part["starter"], height="content",
                                    key=f"starter_{part['id']}_{s.get('edits', 0)}", label_visibility="collapsed")
            if text != part["starter"]:
                part["starter"] = text
                update_part(part)
            if part["kind"] != "call" and "ends_at" not in s:
                phone.send_buttons("send_part", box=".st-key-starter textarea",
                                   email=text.startswith("Subject:"))
        if "ends_at" in s:
            gone = part["minutes"] * 60 - (s.ends_at - time.time())
            st.html(f'<i class="fuse" style="animation-duration:{part["minutes"] * 60}s;'
                    f'animation-delay:-{gone:.1f}s"></i>')
            show_clock()
        done, later, more = st.columns(3)
        if plain_button(done, "Done", icon=":material/check:"):
            after_part(finish_part(part))
            say_ready("One less to worry about.")
            st.rerun()
        if plain_button(later, "Later", icon=":material/schedule:"):
            put_off(part)
            st.rerun()
        if part.get("often", "once") != "once" and plain_button(st, "Stop this reminder", icon=":material/notifications_off:"):
            schedule = [other for other in store.load_schedule() if other["id"] != part["id"]]
            store.save_schedule(schedule)
            after_part(schedule)
            say_ready("I won't remind you of that any more.")
            st.rerun()
        if "ends_at" not in s:
            if plain_button(more, "Start", icon=":material/timer:"):
                s.ends_at = time.time() + (part["minutes"] * 60 if TIMER_SECONDS >= 300 else TIMER_SECONDS)
                st.rerun()
        elif plain_button(more, "Stop"):
            del s.ends_at
            st.rerun()
    answer = get_answer("Want a change? Stuck?")
    if answer:
        with st.spinner("Working on it..."):
            said, s.language = answer
            if do_as_asked(said):
                s.pop("ends_at", None)
                next_page()
            wish = fixer.what_now(said, f"{part['what']}\n{part['starter']}")
            if just_talk(wish, said):
                pass
            elif wish == "done":
                after_part(finish_part(part))
                say_ready("One less to worry about.")
            elif wish == "later":
                put_off(part)
            elif wish == "problem":
                forget_task()
                fix(said)
            elif wish == "change" and fixer.about_time(said):
                store.save_schedule(fixer.change(said, store.load_schedule()))
                s.stage, s.note = "day", ""
                say_ready("I've changed your plan. Have a look.")
            elif part["starter"] and wish == "change":
                part["starter"] = fixer.do_it(part, so_far=part["starter"], wish=said, language=my_wish())
                update_part(part)
                s.edits = s.get("edits", 0) + 1
                say_ready("I've changed it.")
            else:  # a question about the work, so help with that
                with long_wait("Let me think this through. It can take half a minute."):
                    help_with = coach.solve(part["about"] or part["what"], "", part["what"], f"Me: {said}\n",
                                            language=chosen, work=part["starter"])
                coach_says(help_with, spoken=coach.main_point(help_with))
                s.helping = True
        next_page()
    if back_button():  # to their day, where this part is
        s.stage, s.note, s.line, s.audio, s.helping = "day", "", None, None, False
        s.pop("ends_at", None)
        st.rerun()
    if plain_button(st, "Coach me instead"):
        about, group = part["about"] or part["what"], part.get("group")
        language = s.get("language", "en-IN")
        forget_task()
        s.from_group = group  # so that all of it leaves their day when they finish it with the coach
        s.stage, s.want_coach, s.pending = "task", True, ("task", about, language)
        st.rerun()


@st.fragment(run_every=1)
def show_clock():
    left = max(0, int(s.get("ends_at", 0) - time.time()))
    st.metric("Time left", f"{left // 60}:{left % 60:02d}", label_visibility="collapsed")
    if left == 0 and "ends_at" in s:
        del s.ends_at
        say_ready("Time's up. Is it done, or shall I find you another time?")
        st.rerun()


def put_off(part):
    """No scolding: it gets a new time. After three times it also gets shorter."""
    schedule, moved = fixer.move(part, store.load_schedule())
    store.save_schedule(schedule)
    store.save_me(about_you.count(store.load_me(), "moved", part["kind"]))
    s.reward = f"Moved to {when_words(moved)}"
    after_part(schedule)
    say_ready("It kept getting in the way, so I made it shorter and moved it." if moved["moved"] >= 3
              else "No problem. I've found it another time.")


def just_talk(wish, said):
    """They only talk, or ask what is on their plan. Then nothing may change. Returns True if that was it."""
    schedule = store.load_schedule()
    if wish == "ask" and schedule:
        coach_says(fixer.tell_plan(said, schedule, my_wish()))
    elif wish in ("ask", "chat"):
        say_ready("I'm listening. Tell me something new to plan, what you have finished, or what should change.")
    else:
        return False
    return True


def day_page():
    """Their schedule. They can tick things off, start one, or just say what should be different."""
    schedule = store.load_schedule()
    if s.get("line"):
        show_coach(s.get("note", ""))
    else:
        show_line(in_coach_language("Here is your day." if schedule else "Nothing planned. Tell me what you need sorted."))
    with st.container(key="answer"):
        if schedule:
            with st.container(key="todos"):
                for part in schedule:
                    done, name, start = st.columns([1, 6, 2], vertical_alignment="center")
                    if plain_button(done, "Done", icon=":material/check_circle:", key=f"did_{part['id']}"):
                        finish_part(part)
                        st.rerun()
                    late = " · late" if part["late"] else ""
                    if part.get("often", "once") != "once":
                        late += f" · {everyday.OFTEN[part['often']]}"
                    name.html(f'<p class="thing plan-part"><b>{escape(part["what"])}</b>{when_words(part)} · '
                              f'{part["minutes"]} min{late}</p>')
                    if part.get("often"):  # there is nothing to start in a reminder
                        if plain_button(start, "Delete", key=f"gone_{part['id']}"):
                            delete_planned([part])
                            st.rerun()
                    elif plain_button(start, "Open" if part["kind"] == "fixed" or part["starter"] else "Start",
                                      key=f"go_{part['id']}"):
                        with st.spinner("Working on it..."):
                            open_part(part)
                        st.rerun()
            events = [(datetime.fromisoformat(part["start"]), part.get("often", "once"), part["what"]) for part in schedule]
            st.download_button("Remind me of all this", everyday.calendar_file(
                events, [part["minutes"] for part in schedule], [part["id"] for part in schedule]),
                "my-day.ics", "text/calendar", icon=":material/notifications:", on_click="ignore",
                width="stretch")
            wake, reach = st.columns(2)
            if plain_button(wake, "When to get up", icon=":material/alarm:"):
                go_to("alarm")
            if plain_button(reach, "Reach my goals", icon=":material/flag:"):
                go_to("goals")
    answer = get_answer("Not tonight? Tell me" if schedule else "Or type it here")
    if answer:
        with st.spinner("Working on it..."):
            said, s.language = answer
            s.note = ""
            if do_as_asked(said):
                next_page()
            wish = fixer.what_now(said, "\n".join(part["what"] for part in schedule)) if schedule else "problem"
            names = everyday.which_done(said, [part["what"] for part in schedule]) if wish == "done" else []
            finished = [part for part in schedule if part["what"] in names]
            if just_talk(wish, said):
                pass
            elif finished:
                for part in finished:
                    finish_part(part)
                say_ready("One less to worry about.")
            elif wish == "done":  # never guess which one, because it would vanish from their day
                say_ready("Well done! Which one? Tap the tick next to it.")
            elif wish == "stuck":
                show_explained(said)
            elif wish == "problem":
                if fixer.names_problem(said):
                    fix(said)
                else:
                    say_ready("I'm here. Tell me one thing that you need sorted.")
            else:
                before = [(part["what"], part["start"], part["minutes"]) for part in schedule]
                new = fixer.change("not today" if wish == "later" else said, schedule)
                if [(part["what"], part["start"], part["minutes"]) for part in new] == before:
                    say_ready("Nothing had to change. Tell me what should be different, such as: not tonight.")
                else:
                    store.save_schedule(new)
                    say_ready("I've changed your plan. Have a look.")
        next_page()
    if back_button():
        go_to("task")


def alarm_page():
    """When to get up tomorrow, from when they fall asleep and what comes first."""
    schedule, me = store.load_schedule(), store.load_me()
    bed, ready = alarm.known(me)
    if bed and "alarm" not in s:
        s.alarm = alarm.work_out(schedule, bed, ready)
        with st.spinner("Thinking..."):
            say_ready(alarm.in_words(s.alarm, everyday.clock))
    if bed:
        first = s.alarm["first"]
        why = f"{first['what']} · {when_words(first)}" if first else ""
        show_coach(why)
    else:
        show_line(in_coach_language("When do you usually fall asleep?"), note="Then I can say when to get up. It stays on this device")
    with st.container(key="answer"):
        if bed:
            up = s.alarm["up"]
            st.metric("Alarm", everyday.clock(up), label_visibility="collapsed")
            title = f"Get up: {first['what']}" if first else "Get up"
            if connect.has_phone():  # the phone's own clock opens with the time filled in, see MainActivity.kt
                st.link_button("Set the alarm", f"alarm:{up:%H:%M}?{quote(title)}", icon=":material/alarm:",
                               width="stretch")
            else:
                s.reminders = [(up, "once", title)]
                show_reminders()
            if s.alarm["can_move"] and plain_button(st, "Let me sleep longer", icon=":material/bedtime:"):
                store.save_schedule(fixer.start_later(schedule, s.alarm["well_slept"]))
                s.reward = "I moved what could wait"
                s.pop("alarm")
                st.rerun()
        else:
            for place, (label, hour) in zip(st.columns(len(alarm.USUAL)), alarm.USUAL.items()):
                if plain_button(place, label):
                    store.save_me(about_you.add(me, [alarm.fact(hour)]))
                    st.rerun()
    answer = get_answer("Another time? Such as 11:30" if bed else "Or type it, such as 11:30")
    if answer:
        facts = alarm.understand(answer[0])
        if facts:
            store.save_me(about_you.add(me, facts))
            s.pop("alarm", None)
        else:
            s.reward = "Tell me a time, such as 11:30"
        next_page()
    if back_button():
        go_to("day" if schedule else "task")


def goals_page():
    """What they want to reach, with the next small step for each goal."""
    schedule, me = store.load_schedule(), store.load_me()
    mine = goals.find(me)
    if any(not me.get("paths", {}).get(goal) for goal in mine):
        with st.spinner("Thinking..."):
            me = goals.fill(me, mine)
            store.save_me(me)
    steps = [me["paths"][goal][0] for goal in mine if me["paths"][goal]]
    if steps and not s.get("line"):
        with st.spinner("Thinking..."):
            say_ready("Here is your next small step." if len(steps) == 1 else "Here is the next small step for each goal.")
    if steps:
        show_coach()
    else:
        show_line(in_coach_language("What do you want to reach?"), note="I'll find the next small step. You can delete it any time")
    with st.container(key="answer"):
        if steps:
            with st.container(key="found"):
                for step in steps:
                    name, act = st.columns([5, 2], vertical_alignment="center")
                    name.html(f'<p class="thing plan-part"><b>{escape(step["what"])}</b>{escape(step["about"])} · '
                              f'{step["minutes"]} min</p>')
                    if plain_button(act, "Add it", key=f"add_{step['about']}_{step['what']}"):
                        hours = about_you.HOURS.get(about_you.best_time(me), (fixer.DAY_STARTS, fixer.DAY_ENDS))
                        new = fixer.make_schedule([step], hours, [], schedule)[0]
                        new.update(goal=step["about"], group=new["id"])
                        store.save_schedule(sorted([*schedule, new], key=lambda part: part["start"]))
                        store.save_me(goals.take(me, step))
                        s.reward = f"In your day: {when_words(new)}"
                        st.rerun()
            if plain_button(st, "Show me others", icon=":material/refresh:"):
                store.save_me(goals.later(me))
                st.rerun()
    answer = get_answer("Another goal? Tell me" if steps else "Or type it, such as: get a design job")
    if answer:
        with st.spinner("Thinking..."):
            said, s.language = answer
            learned = [fact for fact in about_you.learn(f"My goal: {said}") if goals.A_GOAL.match(fact)]
            if learned:
                store.save_me(about_you.add(me, learned))
                s.line = None
            else:
                s.reward = "Tell me what you want to reach. I keep nothing private, such as health or money"
        next_page()
    if back_button():
        go_to("day" if schedule else "task")


def only_here(works):
    """Your mail and calendar only work on your own computer. Online, everyone would see the owner's."""
    return works and (voice.MOCK or s.visitor is None)


def busy_times():
    """Everything with a set time: the calendar and our own schedule."""
    busy = []
    if only_here(connect.has_calendar()):
        try:
            busy = connect.read_calendar()
        except connect.CannotConnect as problem:
            busy, s.catch_warning = problem.found, str(problem)
    return busy + [(start, start + timedelta(minutes=part["minutes"]), part["what"])
                   for part in store.load_schedule() for start in [datetime.fromisoformat(part["start"])]]


def catch_up(messages):
    show_found(inbox.find_important(messages))


def show_found(items):
    """Say what matters. Nothing of it is saved until they plan it."""
    s.busy = busy_times()
    s.found = inbox.find_clashes(items, s.busy)
    clashes, scams = sum(bool(item["clash"]) for item in items), sum(item["scam"] for item in items)
    serious = next((item["kind"] for item in items if item["kind"] in inbox.SERIOUS), None)
    news = next((item for item in items if item["kind"] == "news"), None)
    s.note = everyday.SCAM_NOTE if scams else ""
    if serious:
        text, s.note = everyday.WARNINGS[serious]
        say_ready(text)
    elif not items:
        say_ready("Nothing needs you. You're all caught up.")
    elif scams == len(items):
        say_ready("Careful, that looks like a scam. Don't answer it, pay or share a code.")
    elif news:  # their own news goes through coach_says(), because say_ready() keeps its lines
        coach_says(f"{own_words('Good news!')} {news['what']}.")
    elif clashes:
        say_ready("Two things are at the same time. I can ask to move one.")
    else:
        say_ready("Here is what matters. I can plan it for you.")


def check_messages(from_apps):
    found, problems = apps.read_all(from_apps)
    catch_up(sorted(found, key=lambda one: one["when"], reverse=True))
    s.catch_warning = problems or s.get("catch_warning", "")


def check_for_me(said):
    """They asked us to look at their mail, messages or calendar, so do it. If we can't, say what is missing."""
    s.stage, s.note, s.line = "catch", "", None
    s.pop("found", None)
    mail, tasks = apps.connected(apps.MESSAGES), apps.connected(apps.TASKS)
    calendar = re.search(r"(?i)calend|कैलेंडर", said)
    try:
        if only_here(tasks) and (calendar or not only_here(mail)) and not (connect.has_phone() and not calendar):
            check_tasks(tasks)
        elif only_here(mail):
            check_messages(mail)
        elif connect.has_phone():
            catch_up(connect.read_phone())
        elif getattr(st, "IN_AN_APP", False) or s.visitor is None:
            say_ready("I can't see your mail yet. Press the gear in the menu, connect it, and ask me again.")
        else:
            say_ready("This website can't open your mail, but the Unstuck app can. You can also paste a message here.")
    except connect.CannotConnect as problem:
        s.catch_warning = str(problem)


def do_as_asked(said):
    """They want the app itself to do something, such as "check my email". Returns True if that was it. Only things that
    they have to do themselves go into their day."""
    page = everyday.which_page(said)
    if page == "catch":
        check_for_me(said)
    elif page == "list" and re.search(r"(?i)\b(add|put|write)\b|जोड़|likh|daal", said):
        s.stage, s.kind, s.result, s.so_far = "everyday", "todo", "", ""
        help_out(re.sub(r"(?i)^\W*(please |can you )*(add|put|write)\s+|\s+(to|on|in) (my|the) [\w -]*list\W*$", "", said))
    elif page == "list":
        go_to("everyday", "todo")
    elif page in ("alarm", "goals"):
        go_to(page)
    elif page == "day":
        s.stage, s.note = "day", ""
        if store.load_schedule():
            coach_says(fixer.tell_plan(said, store.load_schedule(), my_wish()))
        else:
            say_ready("Your day is still empty. Tell me what you need sorted.")
    elif page == "cant":  # be honest, instead of planning "Open Chrome"
        s.stage, s.note = "day", ""
        say_ready("I can't do that one. But I can plan your day, write a message, explain something or find what matters in "
                  "your messages.")
    else:
        return False
    return True


def check_tasks(from_apps):
    """What the task apps have for them. It is sorted already, so Sarvam doesn't see it."""
    found, problems = apps.read_all(from_apps)
    show_found(inbox.from_tasks(found))
    s.note = f"Straight from {apps.label(from_apps)}. Sarvam didn't see it"
    s.catch_warning = problems or s.get("catch_warning", "")


def plan_found(items):
    """Put what we found into their schedule: meetings at their time, and the rest before it is due."""
    minutes = {"meeting": 60, "moved": 60, "issue": 45, "review": 20}
    parts = [{"what": item["what"], "about": item["what"], "minutes": minutes.get(item["kind"], 15),
              "kind": "fixed" if item["exact"] and item["kind"] in ("meeting", "moved") else "do",
              "day": fixer.day_name(item["when"].isoformat()) if item["when"] else "none",
              "time": f"{item['when']:%H:%M}" if item["exact"] and item["kind"] in ("meeting", "moved") else "none"}
             for item in items]
    schedule = store.load_schedule()
    new = fixer.make_schedule(parts, (fixer.DAY_STARTS, fixer.DAY_ENDS), [], schedule)
    for part in new:
        part["group"] = part["id"]
    store.save_schedule(sorted(schedule + new, key=lambda part: part["start"]))


def answer_message(item, text=""):
    """Open the message page for an answer. text is one that we wrote already."""
    language = s.get("language", "en-IN")
    forget_task()
    s.stage, s.kind, s.language = "everyday", "message", language
    s.reference, s.note = f"{item['who']}: {item['text']}", item["what"]
    if text:
        s.result, s.edits = text, 1
        say_ready("Read it, then send it.")
    else:
        say_ready("What should I answer?")


def catch_page():
    """What matters in their mail, calendar and chats."""
    found = s.get("found")
    if s.get("line"):
        show_coach(s.get("note", ""))
    else:
        show_line(in_coach_language("Show me your messages. I'll find what matters."),
                  note="A chat export, a screenshot, or paste an SMS. Sarvam reads it, and we don't save it")
    if s.get("catch_warning"):
        st.warning(s.pop("catch_warning"))
    with st.container(key="answer"):
        if found:
            with st.container(key="found"):
                for item in found:
                    name, act = st.columns([5, 2], vertical_alignment="center")
                    when = f" · {when_words({'start': item['when'].isoformat()})}" if item["when"] and item["exact"] else (
                        f" · by {item['when']:%a} {item['when'].day} {item['when']:%b}" if item["when"] else "")
                    clash = f" · clashes with {escape(item['clash'])}" if item["clash"] else ""
                    title = f"<b>{escape(item['what'])}</b>"
                    if item.get("link"):
                        title = f'<a href="{escape(item["link"])}" target="_blank" rel="noreferrer">{title}</a>'
                    name.html(f'<p class="thing plan-part">{title}{escape(item["who"])}{when}{clash}</p>')
                    if item["scam"] or item["kind"] == "threat":
                        continue
                    label = "Move it" if item["clash"] else "Answer" if item["kind"] in (
                        "reply", "hurting", "news") else "Plan it"
                    if plain_button(act, label, key=f"act_{item['id']}"):
                        with st.spinner("Working on it..."):
                            if label == "Plan it":
                                plan_found([item])
                                s.found = [other for other in found if other is not item]
                                s.reward = "It's in your day"
                            else:
                                answer_message(item, inbox.ask_to_move(item, s.busy) if item["clash"] else "")
                        st.rerun()
            rest = [item for item in found if not item["scam"] and item["kind"] in ("meeting", "moved", "pay", "deadline",
                                                                                           "issue", "review")
                    and not item["clash"]]
            if len(rest) > 1 and st.button("Plan all of it", icon=":material/calendar_add_on:", width="stretch"):
                plan_found(rest)
                s.stage, s.note, s.line = "day", "", None
                s.reward = f"{len(rest)} things are in your day"
                s.pop("found")
                st.rerun()
        else:
            mail, tasks = apps.connected(apps.MESSAGES), apps.connected(apps.TASKS)
            ways = [("Check my phone's messages", "sms", connect.has_phone(), lambda: catch_up(connect.read_phone())),
                    (f"Check my {apps.label(mail)}", "mail", only_here(mail), lambda: check_messages(mail)),
                    (f"Check my {apps.label(tasks)}", "task_alt", only_here(tasks), lambda: check_tasks(tasks))]
            if getattr(st, "IN_AN_APP", False) and not (mail or tasks):
                st.html('<a class="connect" href="/setup#apps">Connect your mail and calendar</a>')
            for label, icon, there, check in ways:
                if there and st.button(label, icon=f":material/{icon}:", width="stretch"):
                    with st.spinner("Looking for what matters..."):
                        try:
                            check()
                        except connect.CannotConnect as problem:
                            s.catch_warning = str(problem)
                    st.rerun()
    answer = get_answer("Something else? Paste it here" if found else "Or paste a message here",
                        None if found else "A chat, or a screenshot")
    if answer:
        with st.spinner("Looking for what matters..."):
            said, s.language = answer
            text = s.pop("reference", "") if said == everyday.PHOTO_ONLY else said
            if len(text.split()) > 14 or not do_as_asked(text):  # a short one can be a request, and not a message to read
                catch_up(connect.read_chat(text))
        next_page()
    if back_button():
        go_to("task")


def cancel_plan(sub):
    """Cancelling is theirs to do, but we put it in their day, in time before the next payment."""
    day = datetime.fromisoformat(sub["next"]) - timedelta(days=1) if sub["next"] else None
    day = max(day, store.now()) if day else None
    schedule = store.load_schedule()
    part = {"what": f"Cancel {sub['name']}", "about": f"Cancel my {sub['name']} subscription", "minutes": 10, "kind": "do",
            "day": fixer.day_name(day.isoformat()) if day else "none", "time": "none"}
    new = fixer.make_schedule([part], (fixer.DAY_STARTS, fixer.DAY_ENDS), [], schedule)
    new[0].update(group=new[0]["id"], sub=sub["id"])
    store.save_schedule(sorted(schedule + new, key=lambda one: one["start"]))
    store.save_subs([{**one, "leaving": True} if one["id"] == sub["id"] else one for one in store.load_subs()])
    s.reward = f"It's in your day: {when_words(new[0])}"


def show_subs(mine):
    """Each subscription, with what it costs and when. They can plan to cancel it, or take it off the list."""
    with st.container(key="subs"):
        for one in mine:
            name, leave, remove = st.columns([6, 2, 1], vertical_alignment="center")
            cost = f" · {'about ' if one['changes'] else ''}{subs.price(one['amount'], one['money'])}" if one["amount"] else ""
            day = datetime.fromisoformat(one["next"]) if one["next"] else None
            about = [subs.OFTEN[one["often"]][0] if one["sure"] else "seen once, so maybe every month"]
            about += [f"next {day:%a} {day.day} {day:%b}"] if day else []
            about += [f"was {subs.price(one['was'], one['money'])}"] if one["was"] else []
            about += ["to be cancelled"] if one["leaving"] else []
            name.html(f'<p class="thing plan-part"><b>{escape(one["name"])}{cost}</b>{escape(" · ".join(about))}</p>')
            if not one["leaving"] and plain_button(leave, "Cancel", key=f"leave_{one['id']}"):
                cancel_plan(one)
                st.rerun()
            if plain_button(remove, "Remove", icon=":material/close:", key=f"remove_{one['id']}"):
                store.save_subs([other for other in mine if other["id"] != one["id"]])
                s.line = None
                st.rerun()


def look_in_mail(from_apps):
    found, s.catch_warning = apps.read_all(from_apps)
    return subs.from_mails(found)


def keep_subs(found):
    """Add what we found to the list, and say so."""
    if found:
        store.save_subs(subs.add(store.load_subs(), found))
        say_ready("I found these. Take off what isn't right.")
    else:
        say_ready("I found no payments that come back.")


def subs_page():
    """Subscriptions and other payments that come back. Statements and SMS are read on this device, see subs.py."""
    mine = subs.roll_on(store.load_subs())
    if mine != store.load_subs():
        store.save_subs(mine)
    costs = f"{subs.total(mine, 12)} a month, {subs.total(mine)} a year" if subs.total(mine) else ""
    if s.get("line"):
        show_coach(costs)
    elif mine:
        show_line(f"You pay about {subs.total(mine, 12)} a month." if costs else "Here is what comes back.",
                  note=f"{subs.total(mine)} a year · only this device keeps it" if costs else "Only this device keeps it")
    else:
        show_line(in_coach_language("What do you pay for again and again?"),
                  note=("A CSV or Excel statement is read on this device" if store.on_own_computer() else
                        "Our server reads a CSV or Excel statement and doesn't keep it") + ". Only photos go to Sarvam")
    if s.get("catch_warning"):
        st.warning(s.pop("catch_warning"))
    with st.container(key="answer"):
        if mine:
            show_subs(mine)
            events = subs.for_calendar([one for one in mine if not one["leaving"]])
            if events:
                st.download_button("Warn me before each one", everyday.calendar_file(events), "renewals.ics", "text/calendar",
                                   icon=":material/notifications:", on_click="ignore", width="stretch")
        mail = apps.connected(apps.RECEIPTS)
        ways = [("Look in my SMS", "sms", connect.has_phone(),
                 lambda: subs.find_recurring(subs.payments_in_sms(connect.read_phone(days=200, most=2000)))),
                (f"Look in my {apps.label(mail)}", "mail", only_here(mail), lambda: look_in_mail(mail))]
        for label, icon, there, look in ways:
            if there and plain_button(st, label, icon=f":material/{icon}:"):
                with st.spinner("Looking for payments that come back..."):
                    try:
                        keep_subs(look())
                    except connect.CannotConnect as problem:
                        s.catch_warning = str(problem)
                st.rerun()
    answer = get_answer("Such as: Netflix 199 on the 5th", "Bank statement")
    if answer:
        with st.spinner("Looking for payments that come back..."):
            said, s.language = answer
            from_file = said == everyday.PHOTO_ONLY
            text = s.pop("reference", "") if from_file else said
            payments = subs.payments_in(text)
            gone = [] if payments or from_file else subs.which_gone(text, mine)
            stop = [] if payments or gone or from_file else subs.to_cancel(text, mine)
            new = [] if payments or gone or stop else subs.from_words(text[:4000])
            if payments:
                keep_subs(subs.find_recurring(payments))
            elif gone:
                store.save_subs([one for one in mine if one not in gone])
                s.reward = f"You save {subs.total(gone)} a year" if subs.total(gone) else "It's off your list"
                say_ready("Good. That's off your list.")
            elif stop:
                for one in stop:
                    cancel_plan(one)
                say_ready("Cancelling it is in your day, in time before the next payment.")
            elif new:
                store.save_subs(subs.add(mine, new))
                say_ready("It's on your list." if all(one["amount"] and one["next"] for one in new)
                          else "It's on your list. Tell me the price and the day too, and I can warn you.")
            else:
                say_ready("I see no payments in that file. Try the statement as CSV." if from_file
                          else "Which one is it, what does it cost, and on which day?")
        next_page()
    if back_button():
        go_to("task")


def about_page():
    """Everything the app has learned about them. They can delete one thing, or all of it."""
    me = store.load_me()
    if "portrait" not in s:
        with st.spinner("Thinking about you..."):
            s.portrait = about_you.portrait(me, language=my_wish())
            s.line, s.audio, s.line_language = s.portrait, None, chosen
    show_line(s.portrait, note="Only this device keeps it. Nothing private, and you can delete any of it")
    known = me["facts"] + about_you.habits(me)
    with st.container(key="answer"):
        if known:
            with st.container(key="facts"):
                for number, fact in enumerate(known):
                    name, act = st.columns([5, 2], vertical_alignment="center")
                    name.html(f'<p class="thing">{escape(fact)}</p>')
                    if number < len(me["facts"]) and plain_button(act, "Forget", key=f"forget_{number}_{fact}"):
                        store.save_me({**me, "facts": [other for other in me["facts"] if other != fact]})
                        s.pop("portrait")
                        st.rerun()
    answer = get_answer("Tell me something about you")
    if answer:
        with st.spinner("Remembering..."):
            learned = about_you.learn(answer[0])
            s.language = answer[1]
            if learned:
                store.save_me(about_you.add(me, learned))
                s.pop("portrait")
            s.reward = "I'll remember that" if learned else "I only keep lasting things, and nothing private"
        next_page()
    voice_button, wipe = st.columns(2)
    if plain_button(voice_button, "Coach's voice", icon=":material/graphic_eq:"):
        s.word, s.stage = random.choice(voice.WORDS), "voice"
        s.line = s.audio = None
        st.rerun()
    if known and plain_button(wipe, "Forget everything"):
        store.forget_me()
        s.pop("portrait")
        st.rerun()
    if back_button():
        go_to("task")


def finish_chore():
    """The message is sent, or the reminder is set. Back to the first page."""
    reward = reward_chore(everyday.KINDS[s.kind][0])
    store.change_todos(remove=[s.get("from_list")])
    forget_task()
    s.reward = reward
    st.rerun()


def go_to(stage, kind=None):
    """Leave what they were doing, and open another page. A task that was going on counts as stopped."""
    if "position" in s and "step" in s:
        store.finish_session(s.position, s.step, None)
    forget_task()
    s.stage = stage
    if kind:
        s.kind = kind
    st.rerun()


# The small arrow in the top right corner. style.css shows its words when the mouse is on it
DOWNLOAD = ('<a class="download" href="https://github.com/Areswastakenwastaken/just-start/releases/tag/apps" target="_blank" '
            'rel="noreferrer" aria-label="Download Unstuck for the full effect"><span>Download for the full effect</span></a>')


def side_menu():
    """People can ask for everything on the first page, so only the main pages always show. The others are shortcuts, and
    fold away under More. They are always there for the page, and style.css hides them."""
    planned, todos = len(store.load_schedule()), len(store.load_todos())
    pages = [("New", "edit_square", "task", None),
             (f"My day ({planned})" if planned else "My day", "calendar_today", "day", None),
             ("Catch me up", "mark_email_unread", "catch", None),
             ("What you know about me", "person", "about", None)]
    more = [("My alarm", "alarm", "alarm", None),
            ("My goals", "flag", "goals", None),
            (f"My list ({todos})" if todos else "My list", "checklist", "everyday", "todo"),
            *((everyday.KINDS[kind][0], everyday.KINDS[kind][1], "everyday", kind)
              for kind in ("message", "explain", "remind", "cook")),
            ("Subscriptions", "autorenew", "subs", None)]

    def show(place, items):
        for label, icon, stage, kind in items:
            is_open = s.stage == stage and s.get("kind") == kind
            if place.button(label, icon=f":material/{icon}:", key=f"page_{kind or stage}", width="stretch",
                            type="secondary" if is_open else "tertiary"):
                go_to(stage, kind)
    show(menu, pages)
    # In a group of its own, because trip.html has to know it: this one doesn't close the menu on a phone
    if menu.container(key="more_button").button("Less" if s.get("more") else "More", icon=f":material/{'expand_less' if s.get('more') else 'more_horiz'}:",
                   key="more_pages", width="stretch", type="tertiary"):
        s.more = not s.get("more")
        st.rerun()
    with menu:
        show(st.container(key="more" if s.get("more") else "more_folded"), more)


def back_button():
    """A small arrow in the corner, next to the menu."""
    with st.container(key="back"):
        return plain_button(st, "Back", icon=":material/arrow_back:")


def everyday_page():
    """Help with a chore. They pick one, then say it or show it, and then the answer is here."""
    kind, result = s.kind, s.get("result")
    _, _, question, photo, change = everyday.KINDS[kind]
    if s.get("line"):
        show_coach(s.get("note", ""))
    else:
        show_line(in_coach_language(question), note=everyday.PRIVACY if kind in ("explain", "remind") else "")
    with st.container(key="answer"):  # above the box for typing, which belongs near your thumb
        if kind == "todo":
            show_todos()
        elif result:
            show_result()
    answered = result or (kind == "todo" and store.load_todos())
    hint = change if answered else "Or type or paste it here"
    # After a warning there is nothing to take a photo of, and one message to answer is enough
    no_photo = answered or s.get("note") or (kind == "message" and "reference" in s)
    answer = get_answer(hint, None if no_photo else photo)
    if answer:
        with st.spinner("Working on it..."):
            said, s.language = answer
            if result and kind == "remind":
                answer_is = everyday.is_it_right(said, result)
                if answer_is == "yes":
                    set_reminder()
                    st.rerun()
                if answer_is == "no":
                    forget_task()
                    s.reward = "Okay, nothing is set"
                    st.rerun()
            wish = everyday.next_wish(said, result) if result and kind == "message" else "change"
            if wish == "done":
                finish_chore()
            if wish == "new":  # it doesn't belong in the message, so start with it on the first page
                language = s.language
                forget_task()
                s.stage, s.pending = "task", ("task", said, language)
                st.rerun()
            help_out(said)
        next_page()
    if back_button():
        go_to("task")
    if result and kind == "remind":
        if plain_button(st, "Yes, set it" if len(s.reminders) == 1 else "Yes, set them", icon=":material/check:"):
            set_reminder()
            st.rerun()
    elif result and plain_button(st, "Done, thanks", icon=":material/check:"):
        finish_chore()


def show_care(language):
    """They may be thinking about hurting themselves, so drop the task and show real help."""
    if "position" in s and "step" in s:  # a finished chore has no step
        store.finish_session(s.position, s.step, None)
    forget_task()
    s.stage, s.strictness, s.language = "care", 0, language
    names = {code: name for name, code in voice.LANGUAGES.items()}
    name, text = chosen or names.get(language, "English"), coach.CARE
    if name != "English":
        try:
            text = voice.translate(text, name)
        except Exception as error:
            print("Translation failed, using English:", error)
    coach_says(text, own_voice=False)  # this should not sound like themselves
    st.rerun()


# Say so when the replies are not real, or the coach just seems to ignore what people say
if voice.MOCK:
    st.html('<p class="practice">Practice mode: the replies are ready-made.</p>')
elif budget.used_up():
    st.html('<p class="practice">Practice mode until midnight: today\'s real replies are '
            'used up.</p>')

# The coach's words go in the middle, and the controls in one small panel underneath.
# The bar for hearing the line again sits in the bottom right corner.
if s.stage != "care":  # nothing may distract there
    side_menu()
    if not getattr(st, "IN_AN_APP", False):  # on the website only: they have the app already
        st.html(DOWNLOAD)
middle = st.container(key="coach")
star = st.container(key="star_button")
replay = st.container(key="replay")
with st.container(key="panel"):
    try:
        if s.get("line") and chosen and chosen != s.line_language:
            with st.spinner(f"Switching to {chosen}..."):
                switch_language()

        if s.stage == "task":
            show_line(in_coach_language("What do you need sorted?" if FIXER else "What are you avoiding right now?"),
                      note=in_coach_language("Such as: write to my landlord, explain how UPI works, or remind me at 9 pm"))
            answer = get_answer()
            if answer:
                with st.spinner("Thinking..."):
                    s.task, s.language = answer
                    if "reference" not in s and everyday.is_trick(s.task):  # they pasted a scam
                        warn_of_trick(s.task)
                        next_page()
                    if not (s.get("coach_only") or s.get("from_list") or s.get("want_coach") or "reference" in s
                            ) and do_as_asked(s.task):
                        next_page()
                    # "Remind me to pay the rent" is a request, and not something they are avoiding
                    coaching = s.get("want_coach") or not FIXER
                    kind = (None if s.get("coach_only") or s.get("from_list") or s.get("want_coach")
                            else everyday.asked_for(s.task))
                    if (kind != "remind" and not everyday.HOW_TO.search(s.task) and not coaching and "reference" not in s
                            and everyday.wants_text(s.task)):
                        fix(s.task, just_write=True)  # "write a toast" needs no plan
                        next_page()
                    if kind == "subs":
                        s.stage, s.pending = "subs", ("subs", s.task, s.language)
                        st.rerun()
                    if kind and (kind != "todo" or coaching):
                        s.kind = kind
                        help_out(s.task)
                        s.stage = "everyday"
                        next_page()
                    if not coaching and ("reference" in s or fixer.names_problem(s.task)):
                        fix(s.task)
                        next_page()
                    if not coaching:
                        s.pending = None
                        say_ready("I'm here. Tell me one thing that you need sorted.")
                        s.stage = "day"
                        next_page()
                    s.chore = None if s.get("coach_only") else everyday.can_do(s.task)
                    named_task = "reference" in s or coach.is_task(s.task)
                    reason = coach.find_reason(s.task) if named_task else ""
                    if reason:  # they already said why, so don't ask
                        ask_about_task(reason)
                    elif named_task:
                        coach_says(coach.ask_blocker(s.task, language=chosen,
                                                     reference=s.get("reference", "")))
                        s.stage = "blocker"
                if named_task:
                    next_page()
                s.pending = None
                st.info("Hi! Tell me one thing you've been putting off, big or small, and I'll "
                        "help you start it.")

        elif s.stage == "alarm":
            alarm_page()

        elif s.stage == "goals":
            goals_page()

        elif s.stage == "catch":
            catch_page()

        elif s.stage == "about":
            about_page()

        elif s.stage == "subs":
            subs_page()

        elif s.stage == "part":
            part_page()

        elif s.stage == "day":
            day_page()

        elif s.stage == "everyday":
            everyday_page()

        elif s.stage == "voice":
            if s.get("line"):  # they have recorded it, so let them hear themselves
                show_coach(note="This is the coach now" if s.audio else "No sound in practice mode")
            else:
                show_line(voice.CONSENT.format(word=s.word), note="Read this aloud. Use only your "
                          "own voice. It is forgotten when you close this page")
            s.setdefault("takes", 0)
            recording = st.audio_input("Record your voice", key=f"voice_{s.takes}",
                                       sample_rate=24000, label_visibility="collapsed")
            if recording:
                with st.spinner("Learning your voice..."):
                    save_voice(recording.getvalue())
                s.takes += 1  # a new key empties the recorder
                st.rerun()
            if "voice_warning" in s:
                st.warning(s.pop("voice_warning"))
            normal, back = st.columns(2)
            if normal.button("Use the normal voice", type="tertiary", width="stretch"):
                s.pop("my_voice", None)
                forget_task()
                st.rerun()
            if back.button("Let's start" if s.get("line") else "Back", type="tertiary",
                           width="stretch"):
                forget_task()
                st.rerun()

        elif s.stage == "blocker":
            answer = get_answer()
            show_coach(note=f"Using {s.reference_name}" if "reference" in s else "")
            offer_to_do_it()
            if answer:
                with st.spinner("Thinking..."):
                    reason, s.language = answer
                    if coach.is_diverting(s.line, reason):
                        s.strictness = coach.new_strictness(s.strictness, "not_done")
                        coach_says(coach.ask_blocker(s.task, s.strictness, language=chosen,
                                                     reference=s.get("reference", "")))
                        next_page()
                    ask_about_task(reason)
                next_page()

        elif s.stage == "details":
            answer = get_answer()
            show_coach(note=f"Question {s.asked} of {coach.FOLLOW_UPS}, to plan it properly")
            if answer:
                with st.spinner("Thinking..."):
                    text, s.language = answer
                    reference = s.get("reference", "")
                    if not s.rested and coach.is_unwell(text, s.line):
                        s.rested, s.strictness = True, 0  # say this once, then trust them
                        coach_says(coach.let_rest(s.task, text, language=chosen))
                        next_page()
                    if coach.is_diverting(s.line, text):
                        s.strictness = coach.new_strictness(s.strictness, "not_done")
                        coach_says(coach.ask_detail(s.task, s.blocker, s.details, s.strictness,
                                                    language=chosen, reference=reference,
                                                    again=True))
                        next_page()
                    details = s.details + f"You: {s.line}\nMe: {text}\n"
                    if s.asked < coach.FOLLOW_UPS:
                        coach_says(coach.ask_detail(s.task, s.blocker, details, s.strictness,
                                                    language=chosen, reference=reference))
                        s.details = details
                        s.asked += 1
                        next_page()
                with st.spinner("Making your plan..."):
                    plan = coach.make_plan(s.task, s.blocker, details, language=chosen,
                                           reference=reference)
                    step = coach.first_step(s.task, s.blocker, plan, s.counts[s.excuse] + 1,
                                            details, s.strictness, language=chosen,
                                            reference=reference)
                    coach_says(step)
                    s.details, s.plan, s.at = details, plan, 0  # at: which step we are on
                    s.position = store.save_session(s.task, s.blocker, s.excuse, step)
                    start_timer()
                next_page()

        elif s.stage == "timer":
            show_coach(note=f"Step {s.at + 1} of {len(s.plan)}")
            sent = spoken()
            answer = sent and read_answer(sent)
            if answer:  # they talked during the step, so treat it as an early check-in
                end_timer()
                s.line, s.audio = s.step, None  # no need to ask how it went
                s.pending = ("check_in", *answer[1:])
                st.rerun()
            gone = TIMER_SECONDS - (s.ends_at - time.time())
            st.html(f'<i class="fuse" style="animation-duration:{TIMER_SECONDS}s;'
                    f'animation-delay:-{gone:.1f}s"></i>')  # the line that burns down
            show_timer()
            left, *between, stuck, right = st.columns(4 if s.get("notes") else 3)
            with left:
                show_plan()
            if between:
                notes = s.notes.splitlines()
                with between[0], st.popover(f"Notes ({len(notes)})", type="tertiary",
                                            width="stretch"):
                    lines = "".join(f"<p>{number}. {escape(note)}</p>"
                                    for number, note in enumerate(notes, 1))
                    st.html(f'<div class="plan">{lines}</div>')
            if stuck.button("I'm stuck", type="tertiary", width="stretch"):
                with st.spinner("Thinking..."):
                    coach_says(coach.ask_problem(s.task, s.step, language=chosen))
                s.talk, s.stage = "", "help"
                st.rerun()
            if right.button("I'm done early", type="tertiary", width="stretch"):
                end_timer()
                st.rerun()
            if st.button("Say it instead of typing", icon=":material/mic:", type="tertiary",
                         width="stretch"):
                s.time_left = s.ends_at - time.time()  # the timer waits while they talk
                s.stage = "draft"
                st.rerun()

        elif s.stage == "draft":
            show_line(s.plan[s.at], note="Say it however it comes out. I'll tidy it up, "
                                         "and you can record more than once.")
            s.setdefault("takes", 0)
            recording = st.audio_input("Record your draft", key=f"take_{s.takes}",
                                       label_visibility="collapsed")
            if recording:
                with st.spinner("Tidying up your words..."):
                    add_to_draft(recording.getvalue())
                s.takes += 1  # a new key empties the recorder for the next part
                st.rerun()
            if "draft_warning" in s:
                st.warning(s.pop("draft_warning"))
            if s.get("draft"):
                s.draft = st.text_area("Your draft", s.draft, height=130,
                                       label_visibility="collapsed")
            check, copy, back = st.columns(3)
            if s.get("draft"):
                with copy:
                    copy_button()
            if back.button("Back to my step", type="tertiary", width="stretch"):
                s.ends_at = time.time() + max(s.time_left, 60)
                s.stage = "timer"
                st.rerun()
            if s.get("draft") and check.button("Check my draft", type="tertiary",
                                               width="stretch"):
                with st.spinner("Reading your draft..."):
                    said = "Here is my work."
                    result = coach.judge_progress(s.plan[s.at], said, s.draft, s.step)
                    # They wrote something, so this is never counted as an excuse
                    carry_on("did_it" if result == "did_it" else "partly", said, s.draft)
                st.rerun()

        elif s.stage == "check_in":
            if s.line is None:  # ask only once, not on every page refresh
                with st.spinner("Time's up..."):
                    coach_says(coach.ask_progress(s.task, s.step, s.strictness,
                                                  chosen))
            show_coach(note=f"Your step was: {s.plan[s.at]}")
            answer = get_answer("Or type, or show a photo")
            done, no, stop = st.columns(3)
            if done.button("I finished it all!", type="tertiary", width="stretch"):
                finish(True)
            if no.button(NOT_STARTED, type="tertiary", width="stretch"):
                answer = (NOT_STARTED, s.language)  # the coach gives a smaller step
            if stop.button("Stop for now", type="tertiary", width="stretch"):
                finish(False)
            if answer:
                with st.spinner("Finding your next step..."):
                    what_they_did, s.language = answer
                    work = s.get("work", "")
                    if what_they_did == NOT_STARTED:  # the button is clear, so no need to judge
                        result = "not_done"
                    else:
                        result = coach.judge_progress(s.plan[s.at], what_they_did, work, s.step)
                    if (result in ("did_it", "too_easy", None) and not work
                            and coach.is_all_done(s.task, s.plan[s.at], what_they_did)):
                        finish(True, store.STEP_POINTS + store.FINISH_POINTS)
                    if result == "struggling":
                        s.talk = ""
                        give_help(what_they_did)
                    else:
                        carry_on(result, what_they_did, work)
                next_page()

        elif s.stage == "help":  # no timer here, so there is no hurry
            show_coach(note=f"Let's fix this first. Your step: {s.plan[s.at]}")
            pdf_button()
            answer, result = get_answer(), None
            fixed, stop = st.columns(2)
            if s.talk and fixed.button("That fixed it", type="tertiary", width="stretch"):
                answer, result = ("That fixed it.", s.language), "solved"
            if stop.button("Stop for now", type="tertiary", width="stretch"):
                finish(False)
            if answer:
                with st.spinner("Working on it..."):
                    what_they_said, s.language = answer
                    result = result or coach.judge_help(s.line, what_they_said)
                    if result == "stuck":
                        give_help(what_they_said)
                    else:
                        carry_on(result, what_they_said)
                next_page()

        elif s.stage == "care":  # no timer, no task and no points here
            show_coach(note=coach.CARE_NOTE)
            if st.button("Back to the start", type="tertiary", width="stretch"):
                forget_task()
                st.rerun()

    except Exception as error:
        st.error(explain(error))
        if s.get("pending"):  # we still have their answer, so they needn't say it again
            s.failed, s.pending = s.pending, None
            st.button("Try again", on_click=try_again, type="tertiary", width="stretch")
