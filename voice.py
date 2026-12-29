"""PERSON 1: voice in and voice out."""
import base64
from array import array
import io
import os
import re
import time
import unicodedata
import wave
from concurrent.futures import ThreadPoolExecutor
from difflib import SequenceMatcher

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


# The first word of a letter's official name, such as "TAMIL LETTER A", tells its language
LETTERS = {"DEVANAGARI": "hi-IN", "BENGALI": "bn-IN", "GUJARATI": "gu-IN", "KANNADA": "kn-IN",
           "MALAYALAM": "ml-IN", "ORIYA": "od-IN", "GURMUKHI": "pa-IN", "TAMIL": "ta-IN",
           "TELUGU": "te-IN"}


def written_language(text, last="en-IN"):
    """The language of typed words. Marathi has the same letters as Hindi, so then look at the
    language they used last."""
    for letter in text:
        language = LETTERS.get(unicodedata.name(letter, "").split(" ")[0])
        if language:
            return last if last == "mr-IN" and language == "hi-IN" else language
    return "en-IN"  # English letters, which may also be Hinglish


def get_client():
    return SarvamAI(api_subscription_key=os.environ["SARVAM_API_KEY"])


def patiently(request):
    """Send a request to Sarvam, and try again if it is worth it. Sarvam allows about 60 chat
    replies a minute, and answers 429 when that is used up. The waits are short, because
    someone is looking at the screen."""
    for wait in (2, 5, 8, None):
        try:
            return request()
        except Exception as error:
            busy = getattr(error, "status_code", None) == 429 and "quota" not in str(error)
            dropped = type(error).__name__ in ("RemoteProtocolError", "ReadError") and wait == 2
            if wait is None or not (busy or dropped):
                raise
            time.sleep(wait)


def listen(wav_bytes):
    """Audio in, (text, language code) out. Clips must be under 30 seconds."""
    if MOCK:
        return "I have to write my lab report but I don't feel like it", "en-IN"
    result = patiently(lambda: get_client().speech_to_text.transcribe(
        file=("clip.wav", wav_bytes, "audio/wav"),
        model="saaras:v4",
        mode="transcribe",
    ))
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
            loud = array("h", clip.readframes(clip.getnframes()))
            # Sarvam hears "yes" in silence. A microphone that is muted still gives a tiny bit of noise
            if not loud or max(max(loud), -min(loud)) < 100:  # the loudest is 32,767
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


# To use someone's own voice, they must read this aloud. A new word each time means that an old
# recording of another person won't work.
CONSENT = ("This is my own voice, and I agree that this coach can use it today. My word is {word}. "
           "I am going to start my task now, one small step at a time.")
WORDS = ["mango", "river", "tiger", "orange", "window", "garden", "cricket", "rocket",
         "elephant", "coconut", "pencil", "monsoon"]
SHORTEST, LONGEST = 5, 15  # seconds of someone's voice that Sarvam needs to copy it


def own_voice_problem(recording, word):
    """Why we can't use this recording as their voice, or None if it is fine."""
    problem = recording_problem(recording)
    if problem or MOCK:
        return problem
    if seconds(recording) < SHORTEST:
        return "That was too short. Please read all of it."
    heard, wanted = (re.sub(r"[^a-z ]", "", text.lower())
                     for text in (listen(recording)[0], CONSENT.format(word=word)))
    if word not in heard or SequenceMatcher(None, heard, wanted).ratio() < 0.7:
        return "That didn't sound like the sentence. Please read it word for word."
    return None


def shorten(recording):
    """Keep only the first part, because Sarvam takes at most 15 seconds of a voice."""
    with wave.open(io.BytesIO(recording)) as clip:
        settings, frames = clip.getparams(), clip.readframes(int(LONGEST * clip.getframerate()))
    shorter = io.BytesIO()
    with wave.open(shorter, "wb") as clip:
        clip.setparams(settings)
        clip.writeframes(frames)
    return shorter.getvalue()


QUIET = 0.25  # seconds before each reply. Headphones need a moment to wake up, and swallowed the first word


def with_quiet(wav_bytes):
    """Put a moment of quiet before the voice. Returns (the sound, does it begin in the middle of a word). Sarvam sometimes
    cuts off the start of the first word: 3 of 62 clips were loud within the first 10 milliseconds."""
    try:
        with wave.open(io.BytesIO(wav_bytes)) as clip:
            shape, frames = clip.getparams(), clip.readframes(clip.getnframes())
        if shape.sampwidth != 2 or not frames:
            return wav_bytes, False
        sound = array("h", frames)
        size = max(1, shape.framerate // 100) * shape.nchannels  # 10 milliseconds
        loud = [sum(map(abs, sound[at:at + size])) / size for at in range(0, len(sound), size)]
        cut_off = loud[0] > 0.2 * sorted(loud)[int(len(loud) * 0.9)] > 0
        file = io.BytesIO()
        with wave.open(file, "wb") as clip:
            clip.setparams(shape)
            clip.writeframes(bytes(int(QUIET * shape.framerate) * shape.nchannels * 2) + frames)
        return file.getvalue(), cut_off
    except (wave.Error, EOFError, ValueError):  # another kind of sound file: play it as it is
        return wav_bytes, False


def speak(text, language, own_voice=None):
    """Text in, WAV bytes out. Returns None if there is nothing to play. own_voice is a
    recording of the user, and then the coach sounds like them."""
    if MOCK or budget.used_up() or language not in LANGUAGES.values():
        return None
    if own_voice:
        try:
            # Sending the recording each time means that Sarvam doesn't save the voice
            result = patiently(lambda: get_client().voice_cloning.convert(
                text=text[:1000],
                ref_audio=("voice.wav", own_voice, "audio/wav"),
                language_code=language,
                output_audio_codec="wav",
            ))
            budget.add(len(text[:1000]) * budget.OWN_VOICE)
            return with_quiet(base64.b64decode(result.audio_b64))[0]
        except Exception as error:
            print("Their own voice failed, using the normal one:", error)
    for _ in range(3 if len(text) < 300 else 1):  # if a word is cut off, ask again. A long text would take too long
        result = patiently(lambda: get_client().text_to_speech.convert(
            text=text[:2500],
            language_code=language,
            model="bulbul:v3",
            speaker="shubh",  # TODO: try other voices
        ))
        budget.add(len(text[:2500]) * budget.SPEAK)
        sound, cut_off = with_quiet(base64.b64decode(result.audios[0]))
        if not cut_off:
            break
        print("The first word was cut off, so asking for it again")
    return sound


def translate(text, language_name):
    """Put a line the coach already said into another language."""
    if MOCK:
        return f"[{language_name}] {text}"
    if budget.used_up():
        return text
    text = " ".join(text.split())[:1000]  # it stops at a new line, and at 1,000 letters
    result = patiently(lambda: get_client().text.translate(
        input=text,
        source_language_code="auto",
        target_language_code=LANGUAGES[language_name],
        model="mayura:v1",
        mode="modern-colloquial",  # everyday speech, not formal
    ))
    budget.add(len(text) * budget.TRANSLATE)
    return (result.translated_text or "").strip() or text  # never leave the screen blank


def translate_all(lines, language_name):
    """Translate several lines at the same time, such as the steps of a plan."""
    with ThreadPoolExecutor(5) as pool:
        return list(pool.map(lambda line: translate(line, language_name), lines))
