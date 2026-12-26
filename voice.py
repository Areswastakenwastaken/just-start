"""PERSON 1: voice in and voice out."""
import base64
import io
import os
import wave
from concurrent.futures import ThreadPoolExecutor

from sarvamai import SarvamAI

import budget

MOCK = os.getenv("MOCK") == "1"  # MOCK=1 runs the app without using any credits

MAX_SECONDS = 30  # the longest recording that Sarvam takes in one go

# Bulbul v3 speaks these languages. For others the app shows text only.
LANGUAGES = {
    "English": "en-IN", "Hindi": "hi-IN", "Bengali": "bn-IN", "Gujarati": "gu-IN",
    "Kannada": "kn-IN", "Malayalam": "ml-IN", "Marathi": "mr-IN", "Odia": "od-IN",
    "Punjabi": "pa-IN", "Tamil": "ta-IN", "Telugu": "te-IN",
}


def get_client():
    return SarvamAI(api_subscription_key=os.environ["SARVAM_API_KEY"])


def listen(wav_bytes):
    """Audio in, (text, language code) out. Clips must be under 30 seconds."""
    if MOCK:
        return "I have to write my lab report but I don't feel like it", "en-IN"
    result = get_client().speech_to_text.transcribe(
        file=("clip.wav", wav_bytes, "audio/wav"),
        model="saaras:v4",
        mode="transcribe",
    )
    budget.add(seconds(wav_bytes) * budget.LISTEN)
    return result.transcript.strip(), result.language_code or "en-IN"


def seconds(wav_bytes):
    """How long a recording is."""
    with wave.open(io.BytesIO(wav_bytes)) as clip:
        return clip.getnframes() / clip.getframerate()


def recording_problem(wav_bytes):
    """What is wrong with a recording, in words for the user. None means it is fine."""
    if budget.used_up() and not MOCK:
        return "Today's real replies are used up, so I can't listen. Please type instead."
    try:
        if seconds(wav_bytes) > MAX_SECONDS:
            return f"That was over {MAX_SECONDS} seconds. Please say it in shorter parts."
        with wave.open(io.BytesIO(wav_bytes)) as clip:
            if not any(clip.readframes(clip.getnframes())):  # Sarvam hears "yes" in this
                return "I heard only silence. Check that your microphone isn't muted."
    except (wave.Error, EOFError):
        return "That recording didn't work. Please record it again."
    return None


def dictate(wav_bytes, step, reference=""):
    """Audio in, tidy written text out: no "umm", and with punctuation. The words stay
    their own. listen() is for talking to the coach, this is for writing out loud."""
    if MOCK:
        return "Honey bees live in large groups called colonies. Each one has a single queen."
    context = {"text": f"A student is saying a first draft out loud. Their step: {step}"[:2000]}
    if reference:
        context["reference"] = reference[:50_000]  # helps it spell names and terms
    result = get_client().dictate.transcribe(
        file=("clip.wav", wav_bytes, "audio/wav"),
        mode="codemix",  # keeps English words in English letters when languages are mixed
        style={"preset": "clean", "rules": "Keep the speaker's own words, order and "
               "language. Do not add, explain or improve anything."},
        context=context,
    )
    budget.add(seconds(wav_bytes) * budget.LISTEN)
    return result.text.strip()


def speak(text, language):
    """Text in, WAV bytes out. Returns None if there is nothing to play."""
    if MOCK or budget.used_up() or language not in LANGUAGES.values():
        return None
    result = get_client().text_to_speech.convert(
        text=text[:2500],
        language_code=language,
        model="bulbul:v3",
        speaker="shubh",  # TODO: try other voices
    )
    budget.add(len(text[:2500]) * budget.SPEAK)
    return base64.b64decode(result.audios[0])


def translate(text, language_name):
    """Put a line the coach already said into another language."""
    if MOCK:
        return f"[{language_name}] {text}"
    if budget.used_up():
        return text
    text = " ".join(text.split())[:1000]  # it stops at a new line, and at 1,000 letters
    result = get_client().text.translate(
        input=text,
        source_language_code="auto",
        target_language_code=LANGUAGES[language_name],
        model="mayura:v1",
        mode="modern-colloquial",  # everyday speech, not formal
    )
    budget.add(len(text) * budget.TRANSLATE)
    return result.translated_text


def translate_all(lines, language_name):
    """Translate several lines at the same time, such as the steps of a plan."""
    with ThreadPoolExecutor(5) as pool:
        return list(pool.map(lambda line: translate(line, language_name), lines))
