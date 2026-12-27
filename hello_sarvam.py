"""One small test call to Sarvam. Uses a tiny amount of credit."""
import os

from pathlib import Path

from dotenv import load_dotenv
from sarvamai import SarvamAI

import safe

safe.load_keys(Path(os.getenv("UNSTUCK_FOLDER") or Path.home() / "Unstuck"))  # the locked key
load_dotenv()  # reads SARVAM_API_KEY from the .env file

client = SarvamAI(api_subscription_key=os.environ["SARVAM_API_KEY"])

reply = client.chat.completions(
    model="sarvam-105b-conversations",
    messages=[{"role": "user", "content": "Say hello in Hindi and English, in one sentence."}],
)

print(reply.choices[0].message.content)
