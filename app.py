"""PERSON 3: the web page and timer. Run with: streamlit run app.py"""
import os
import time

import streamlit as st
from dotenv import load_dotenv

load_dotenv()  # must come before the imports below, which read settings

import coach
import store
import voice

TIMER_SECONDS = int(os.getenv("TIMER_SECONDS", "300"))

st.set_page_config(page_title="Just Start", page_icon="⏱️")
st.title("Just Start")

if not voice.MOCK and not os.getenv("SARVAM_API_KEY"):
    st.error("No API key found. Copy .env.example to .env and add your key.")
    st.stop()

# The app moves through four stages: task -> blocker -> timer -> check_in
# After check_in it goes back to timer with a new step, until the user stops.
s = st.session_state
if "stage" not in s:
    s.stage = "task"
    s.strictness = 0  # 0 is kind, 3 is very strict
    s.retries = 0     # how often they dodged the blocker question


def get_answer(prompt):
    """Let the user speak or type. Returns (text, language), or None if waiting."""
    clip = st.audio_input(prompt, key=f"mic_{s.stage}_{s.retries}")
    with st.form(f"form_{s.stage}_{s.retries}"):
        typed = st.text_input("Or type it")
        sent = st.form_submit_button("Send")
    if sent and typed.strip():
        return typed.strip(), s.get("language", "en-IN")
    if clip:
        text, language = voice.listen(clip.getvalue())
        if text:
            return text, language
        st.warning("I didn't catch that. Please record it again.")
    return None


def coach_says(text):
    """Save the coach's line and its audio, so page refreshes don't pay for it again."""
    s.line = text
    s.audio = None
    try:
        s.audio = voice.speak(text, s.language)
    except Exception as error:
        print("Speech failed, showing text only:", error)


def show_coach():
    st.subheader(s.line)
    if s.audio:
        st.audio(s.audio, format="audio/wav", autoplay=True)


@st.fragment(run_every=1)
def show_timer():
    left = max(0, int(s.ends_at - time.time()))
    st.metric("Time left", f"{left // 60}:{left % 60:02d}")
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


def finish(started):
    store.finish_session(s.position, s.step, started)
    s.clear()
    st.rerun()


try:
    if s.stage == "task":
        answer = get_answer("What are you avoiding right now?")
        if answer:
            with st.spinner("Thinking..."):
                s.task, s.language = answer
                coach_says(coach.ask_blocker(s.task))
            s.stage = "blocker"
            st.rerun()

    elif s.stage == "blocker":
        st.caption(f"You said: {s.task}")
        show_coach()
        answer = get_answer("What's stopping you?")
        if answer:
            with st.spinner("Finding your first step..."):
                s.blocker, s.language = answer
                if coach.is_diverting(s.line, s.blocker):
                    s.strictness = coach.new_strictness(s.strictness, "not_done")
                    s.retries += 1  # gives us an empty microphone and text box
                    coach_says(coach.ask_blocker(s.task, s.strictness))
                    st.rerun()
                counts = store.count_excuses()
                excuse = coach.find_repeat(s.blocker, list(counts)) or s.blocker
                step = coach.first_step(s.task, s.blocker, counts[excuse] + 1,
                                        s.strictness)
                s.position = store.save_session(s.task, s.blocker, excuse, step)
                start_timer(step)
            st.rerun()

    elif s.stage == "timer":
        show_coach()
        show_timer()
        if st.button("I'm done early"):
            end_timer()
            st.rerun()

    elif s.stage == "check_in":
        if s.line is None:  # ask only once, not on every page refresh
            with st.spinner("Time's up..."):
                coach_says(coach.ask_progress(s.task, s.step, s.strictness))
        st.caption(f"Your step was: {s.step}")
        show_coach()
        answer = get_answer("What did you get done?")
        if answer:
            with st.spinner("Finding your next step..."):
                what_they_did, s.language = answer
                result = coach.judge_progress(s.step, what_they_did)
                s.strictness = coach.new_strictness(s.strictness, result)
                start_timer(coach.check_in(s.task, s.blocker, s.step, what_they_did,
                                           s.strictness))
            st.rerun()

        st.caption("Or stop here for now:")
        yes, no = st.columns(2)
        if yes.button("Stop, I got started"):
            finish(True)
        if no.button("Stop, I didn't start"):
            finish(False)

except Exception as error:
    st.error(f"Something went wrong: {error}")
