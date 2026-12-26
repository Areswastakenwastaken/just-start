"""PERSON 3: the web page and timer. Run with: streamlit run app.py"""
import os
import time
from html import escape
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

load_dotenv()  # must come before the imports below, which read settings

import coach
import reader
import rocket
import store
import voice

TIMER_SECONDS = int(os.getenv("TIMER_SECONDS", "300"))
SAME_AS_ME = "Same as me"
NOT_STARTED = "I didn't start"

st.set_page_config(page_title="Unstuck", page_icon="⏱️")
st.html(Path(__file__).with_name("style.css"))  # makes the rocket trip fill the window

if not voice.MOCK and not os.getenv("SARVAM_API_KEY"):
    st.error("No API key found. Copy .env.example to .env and add your key.")
    st.stop()

# The app moves through four stages: task -> blocker -> timer -> check_in
# After check_in it goes back to timer with a new step, until the user stops.
s = st.session_state
if "stage" not in s:
    s.stage = "task"
    s.strictness = 0  # 0 is kind, 3 is very strict
if "visitor" not in s:
    s.visitor = store.find_visitor()
if s.visitor:  # a cookie lets the app recognise this browser next time, for a year
    st.html(f'<script>document.cookie = "visitor={s.visitor}; max-age=31536000; '
            'path=/; SameSite=Lax; Secure"</script>', unsafe_allow_javascript=True)

# Today's points are the rocket's fuel. The app's name shows on the first page only.
rocket.draw(store.points_today(), show_title=s.stage == "task")

# Rewards are saved in "reward" first, because the page reloads after each answer
if "reward" in s:
    st.toast(s.pop("reward"), icon="🚀")

# The menu shows on every stage, so the language can be changed at any time
with st.container(key="language"):
    st.selectbox("Coach speaks", [SAME_AS_ME, *voice.LANGUAGES], key="coach_language")
chosen = None if s.coach_language == SAME_AS_ME else s.coach_language


def get_answer():
    """Let the user speak, type or add a file. Returns (text, language), or None if waiting."""
    sent = st.chat_input("Type, talk or add a file", key=f"answer_{s.stage}",
                         accept_audio=True, accept_file=True,
                         file_type=reader.FILE_TYPES, max_upload_size=reader.MAX_MB)
    if sent is None:
        return None
    text, language = sent.text.strip(), s.get("language", "en-IN")
    if not text and sent.audio:
        text, language = voice.listen(sent.audio.getvalue())
        if not text:
            st.warning("I didn't catch that. Please record it again.")
            return None
    if sent.files and not save_file(sent.files[0]):
        return None
    if not text and sent.files:  # they sent a file without saying anything
        if s.stage == "blocker":
            st.info("Got your file. Now tell me what's stopping you.")
            return None
        text = ("Here is my work." if s.stage == "check_in"
                else f"The task in my file, {sent.files[0].name}")
    return (text, language) if text else None


def save_file(file):
    """At the check-in a file is their work. Before that it is something to refer to."""
    try:
        with st.spinner("Reading your file..."):
            text = reader.read_file(file.name, file.getvalue())
    except reader.CannotRead as problem:
        st.warning(str(problem))
        return False
    if s.stage == "check_in":
        s.work = text
    else:
        s.reference = text
        s.reference_name = file.name
    return True


def coach_says(text):
    """Save the coach's line and its audio, so page refreshes don't pay for it again."""
    s.line = text
    s.line_language = chosen
    s.audio = None
    try:
        s.audio = voice.speak(text, voice.LANGUAGES.get(chosen, s.language))
    except Exception as error:
        print("Speech failed, showing text only:", error)


def switch_language():
    """Repeat the current line in the newly chosen language."""
    s.line_language = chosen  # set first, so a failure is not retried forever
    try:
        line = voice.translate(s.line, chosen)
        if "step" in s:
            s.step = line if s.step == s.line else voice.translate(s.step, chosen)
        coach_says(line)
    except Exception as error:
        print("Translation failed:", error)
        st.warning(f"I couldn't repeat that in {chosen}, but my next reply will be.")


def show_line(text, note=""):
    """Put a line in the middle of the screen. The words float in one after another."""
    words = " ".join(f'<span style="animation-delay:{i * 0.07:.2f}s">{escape(word)}</span>'
                     for i, word in enumerate(text.split()))
    size = "long" if len(text) > 150 else "short"
    middle.html(f'<p class="note">{escape(note)}</p><p class="line {size}">{words}</p>')


def show_coach(note=""):
    show_line(s.line, note)
    if s.audio:
        replay.audio(s.audio, format="audio/wav", autoplay=True)


@st.fragment(run_every=1)
def show_timer():
    left = max(0, int(s.ends_at - time.time()))
    st.metric("Time left", f"{left // 60}:{left % 60:02d}", label_visibility="collapsed")
    if left == 0:
        end_timer()
        st.rerun()


def start_timer(step):
    """Say the step aloud and start counting down."""
    s.step = step
    coach_says(step)
    s.ends_at = time.time() + TIMER_SECONDS
    s.stage = "timer"


def end_timer():
    s.line = None  # so the check_in stage knows it still has to ask its question
    s.stage = "check_in"


def give_points(points, reason):
    """Save the points and return the message to show after the page reloads."""
    old_place = rocket.last_place(store.points_today())
    store.add_points(s.position, points)
    new_place = rocket.last_place(store.points_today())
    message = f"+{points} fuel! {reason}"
    if new_place > old_place:
        message += f" You reached {rocket.PLACES[new_place][0]}!"
    return message


def finish(finished):
    """End the session and go back to the first page."""
    # If they only stopped for now, we don't know whether they started, so save None
    store.finish_session(s.position, s.step, True if finished else None)
    reward = None
    if finished:
        reward = give_points(store.FINISH_POINTS, "You finished the whole task.")
    for key in list(s.keys()):
        if key not in ("coach_language", "visitor"):  # keep these for the next task
            del s[key]
    if reward:
        s.reward = reward
    st.rerun()


# The coach's words go in the middle, and the controls in one small panel underneath.
# The bar for hearing the line again sits in the bottom right corner.
middle = st.container(key="coach")
replay = st.container(key="replay")
with st.container(key="panel"):
    try:
        if s.get("line") and chosen and chosen != s.line_language:
            with st.spinner(f"Switching to {chosen}..."):
                switch_language()

        if s.stage == "task":
            show_line("What are you avoiding right now?")
            answer = get_answer()
            if answer:
                with st.spinner("Thinking..."):
                    s.task, s.language = answer
                    coach_says(coach.ask_blocker(s.task, language=chosen,
                                                 reference=s.get("reference", "")))
                s.stage = "blocker"
                st.rerun()

        elif s.stage == "blocker":
            answer = get_answer()
            show_coach(note=f"Using {s.reference_name}" if "reference" in s else "")
            if answer:
                with st.spinner("Finding your first step..."):
                    s.blocker, s.language = answer
                    if coach.is_diverting(s.line, s.blocker):
                        s.strictness = coach.new_strictness(s.strictness, "not_done")
                        coach_says(coach.ask_blocker(s.task, s.strictness, language=chosen,
                                                     reference=s.get("reference", "")))
                        st.rerun()
                    counts = store.count_excuses()
                    excuse = coach.find_repeat(s.blocker, list(counts)) or s.blocker
                    step = coach.first_step(s.task, s.blocker, counts[excuse] + 1,
                                            s.strictness, language=chosen,
                                            reference=s.get("reference", ""))
                    s.position = store.save_session(s.task, s.blocker, excuse, step)
                    start_timer(step)
                st.rerun()

        elif s.stage == "timer":
            show_coach()
            gone = TIMER_SECONDS - (s.ends_at - time.time())
            st.html(f'<i class="fuse" style="animation-duration:{TIMER_SECONDS}s;'
                    f'animation-delay:-{gone:.1f}s"></i>')  # the line that burns down
            show_timer()
            if s.get("notes"):
                with st.popover("Notes on your work", type="tertiary", width="stretch"):
                    for note in s.notes.splitlines():
                        st.html(f"<p>{escape(note)}</p>")
            if st.button("I'm done early", type="tertiary", width="stretch"):
                end_timer()
                st.rerun()

        elif s.stage == "check_in":
            if s.line is None:  # ask only once, not on every page refresh
                with st.spinner("Time's up..."):
                    coach_says(coach.ask_progress(s.task, s.step, s.strictness,
                                                  chosen))
            show_coach(note=f"Your step was: {s.step}")
            answer = get_answer()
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
                    work = s.pop("work", "")
                    reference = s.get("reference", "")
                    s.notes = coach.find_mistakes(s.task, s.step, work, reference,
                                                  language=chosen) if work else ""
                    if what_they_did == NOT_STARTED:  # the button is clear, so no need to judge
                        result = "not_done"
                    else:
                        result = coach.judge_progress(s.step, what_they_did, work)
                    s.strictness = coach.new_strictness(s.strictness, result)
                    start_timer(coach.check_in(s.task, s.blocker, s.step, what_they_did,
                                               s.strictness, language=chosen,
                                               reference=reference, notes=s.notes))
                    if result == "did_it":
                        s.reward = give_points(store.STEP_POINTS, "Step done.")
                st.rerun()

    except Exception as error:
        st.error(f"Something went wrong: {error}")
