"""PERSON 1: voice in and voice out."""
import base64
import os

from sarvamai import SarvamAI

MOCK = os.getenv("MOCK") == "1"  # MOCK=1 runs the app without using any credits

# Bulbul v3 speaks these languages. For others the app shows text only.
SPEAKABLE = {"bn-IN", "en-IN", "gu-IN", "hi-IN", "kn-IN", "ml-IN",
             "mr-IN", "od-IN", "pa-IN", "ta-IN", "te-IN"}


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
    return result.transcript.strip(), result.language_code or "en-IN"


def speak(text, language):
    """Text in, WAV bytes out. Returns None if there is nothing to play."""
    if MOCK or language not in SPEAKABLE:
        return None
    result = get_client().text_to_speech.convert(
        text=text[:2500],
        language_code=language,
        model="bulbul:v3",
        speaker="shubh",  # TODO: try other voices
    )
    return base64.b64decode(result.audios[0])
