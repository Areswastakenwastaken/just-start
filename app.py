"""PERSON 3: the web page and timer. Run with: streamlit run app.py"""
import io
import os
import random
import time
from html import escape
from pathlib import Path
from types import SimpleNamespace

import streamlit as st
from dotenv import load_dotenv

load_dotenv()  # must come before the imports below, which read settings

import budget
import coach
import eyes
import reader
import rocket
import store
import talk
import voice

TIMER_SECONDS = int(os.getenv("TIMER_SECONDS", "300"))
SAME_AS_ME = "Same as me"
NOT_STARTED = "I didn't start"

st.set_page_config(page_title="Unstuck", page_icon=str(Path(__file__).with_name("icon.png")))
st.html(Path(__file__).with_name("style.css"))  # makes the sky fill the window

if not voice.MOCK and not os.getenv("SARVAM_API_KEY"):
    st.error("No API key found. Copy .env.example to .env and add your key.")
    st.stop()

# The app moves through these stages: task -> blocker -> details -> timer -> check_in
# After check_in it goes back to timer with the next step, until the plan is finished.
# Someone who is stuck goes to the help stage first, and then back to the same step.
# In the voice stage, before a task, they record their voice so that the coach sounds like them.
# In the draft stage they say their work out loud instead of typing it.
# If they sound like they may hurt themselves, everything stops and the care stage shows help.
s = st.session_state
if "stage" not in s:
    s.stage = "task"
    s.strictness = 0  # 0 is kind, 3 is very strict
if "visitor" not in s:
    visitor = store.find_visitor()
    if visitor == "":
        st.stop()  # the browser answers in a moment, and then the page runs again
    s.visitor = visitor

# Today's points make the star grow old. The app's name shows on the first page only.
rocket.draw(store.points_today(), show_title=s.stage == "task")

# Rewards are saved in "reward" first, because the page reloads after each answer
if "reward" in s:
    st.toast(s.pop("reward"), icon=":material/check:")

# The menu shows on every stage, so the language can be changed at any time
with st.container(key="language"):
    st.selectbox("Coach speaks", [SAME_AS_ME, *voice.LANGUAGES], key="coach_language")
chosen = None if s.coach_language == SAME_AS_ME else s.coach_language


def get_answer():
    """Let the user speak, type or add a file. Returns (text, language), or None if waiting."""
    hint = "Or type, or show a photo" if s.stage == "check_in" else "Or type, or add a file"
    typed = st.chat_input(hint, key=f"answer_{s.stage}", accept_file=True,
                          file_type=reader.FILE_TYPES, max_upload_size=reader.MAX_MB)
    talked = spoken()  # always ask for both, or the star's button would vanish for a moment
    sent = typed or talked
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
    if not text and sent.audio:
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
        text = ("Here is my work." if s.stage in ("check_in", "help")
                else f"The task in my file, {sent.files[0].name}")
    danger = coach.find_danger(text)
    if danger == "crisis":
        show_care(language)
    if danger == "harmful":
        st.warning("I can't help with something that could hurt someone. "
                   "Tell me about something else.")
        return None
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
    try:
        if eyes.is_photo(file.name) and not budget.used_up():
            with st.spinner("Looking at your photo..."):
                photo = eyes.shrink(file.getvalue())
                if photo:
                    text = see(photo, s.plan[s.at] if is_work else "")
        if not text:  # not a photo, or a photo of a page of writing
            photo = None
            with st.spinner("Reading your file..."):
                text = reader.read_file(file.name, file.getvalue())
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
    """Put a photo into words. If that fails, reading its text may still work."""
    try:
        return eyes.describe(photo, step)
    except Exception as error:
        print("Looking at the photo failed:", error)
        return ""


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


def switch_language():
    """Repeat the current line in the newly chosen language."""
    s.line_language = chosen  # set first, so a failure is not retried forever
    try:
        parts = [part for part in s.line.splitlines() if part.strip()]
        line = "\n\n".join(voice.translate_all(parts, chosen))
        if "step" in s:
            s.step = line if s.step == s.line else voice.translate(s.step, chosen)
        coach_says(line, spoken=coach.main_point(line) if s.stage == "help" else None)
        if "plan" in s:
            s.plan = voice.translate_all(s.plan, chosen)
    except Exception as error:
        print("Translation failed:", error)
        st.warning(f"I couldn't repeat that in {chosen}, but my next reply will be.")


def show_line(text, note="", always=True):
    """Put a line in the middle of the screen. The words float in one after another.
    trip.html hides them while the coach can be heard, unless they must always show.
    A very long answer gets a box that scrolls, so it takes no more room than a short one."""
    first, *rest = [part for part in text.splitlines() if part.strip()]
    words = " ".join(f'<span style="animation-delay:{i * 0.07:.2f}s">{escape(word)}</span>'
                     for i, word in enumerate(first.split()))
    more = "".join(f'<p class="more">{escape(part)}</p>' for part in rest)
    size = "long" if len(text) > 150 else "short"
    if always or len(text) > 450:
        size += " always"
    if len(text) > 450:
        size += " scroll"
        note = f"{note} · Scroll to read it all" if note else "Scroll to read it all"
    middle.html(f'<p class="note">{escape(note)}</p>'
                f'<div class="line {size}" tabindex="0"><p>{words}</p>{more}</div>')


def show_coach(note=""):
    show_line(s.line, note, always=not s.audio or s.stage == "care")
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


def give_help(problem):
    """Suggest a way to fix what they are stuck on, then ask if it worked."""
    talk = s.talk + f"Me: {problem}\n"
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
    forget_task()
    if reward:
        s.reward = reward
    st.rerun()


def forget_task():
    for key in list(s.keys()):
        if key not in ("coach_language", "visitor", "my_voice"):  # keep these for the next task
            del s[key]


def show_care(language):
    """They may be thinking about hurting themselves, so drop the task and show real help."""
    if "position" in s:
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
middle = st.container(key="coach")
star = st.container(key="star_button")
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
            if st.button("Change the coach's voice" if "my_voice" in s
                         else "Hear the coach in your own voice", icon=":material/graphic_eq:",
                         type="tertiary", width="stretch"):
                s.word = random.choice(voice.WORDS)
                s.stage = "voice"
                st.rerun()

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
