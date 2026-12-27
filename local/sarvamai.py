"""A small Sarvam client for the phone and desktop apps. The official one needs a part that can't be
installed inside an Android app. It sends the same requests, and voice.py uses it in the same way."""
import json
from types import SimpleNamespace

import httpx

BASE = "https://api.sarvam.ai/"
connection = httpx.Client(base_url=BASE, timeout=60)  # one for all, because that is faster


class SarvamError(Exception):
    """status_code says what went wrong, such as 429 for too many requests."""
    def __init__(self, status_code, body):
        super().__init__(f"status_code: {status_code}, body: {str(body)[:300]}")
        self.status_code, self.body = status_code, body


class ReadTimeout(Exception):
    pass


class Answer(SimpleNamespace):
    """The reply with dots. A part that is missing is None."""
    def __getattr__(self, name):
        return None


def with_dots(value, path=""):
    if isinstance(value, dict):
        # These two are looked up by a name that we chose, so they stay dicts
        parts = {key: with_dots(part, key) for key, part in value.items()}
        return parts if path in ("answers", "probabilities") else Answer(**parts)
    return [with_dots(part, path) for part in value] if isinstance(value, list) else value


class SarvamAI:
    def __init__(self, api_subscription_key):
        self.key = api_subscription_key
        self.chat = SimpleNamespace(completions_v2=self.sender("v2/chat/completions"))
        self.decisions = SimpleNamespace(create=self.sender("v2/systemone"))
        self.text = SimpleNamespace(translate=self.sender("translate"))
        self.text_to_speech = SimpleNamespace(convert=self.sender("text-to-speech"))
        self.speech_to_text = SimpleNamespace(transcribe=self.sender("speech-to-text"))
        self.dictate = SimpleNamespace(transcribe=self.sender("v2/dictate"))
        self.voice_cloning = SimpleNamespace(convert=self.sender("voices/clone"))
        self.doc_ai = SimpleNamespace(
            parse=self.sender("doc-ai/v1/job/parse"),
            get_status=lambda job_id: self.send("GET", f"doc-ai/v1/job/{job_id}/status"),
            get_results=lambda job_id: self.send("GET", f"doc-ai/v1/job/{job_id}/results"))

    def sender(self, path):
        def send(request_options=None, **what):
            seconds = (request_options or {}).get("timeout_in_seconds", 60)
            files = {key: value for key, value in what.items() if key in ("file", "ref_audio")}
            if not files:
                return self.send("POST", path, seconds, json=what)
            fields = []
            for key, value in files.items():  # one file, or a list of them
                fields += [(key, one) for one in (value if isinstance(value, list) else [value])]
            for key, value in what.items():
                if key not in files and isinstance(value, dict):
                    fields.append((key, (None, json.dumps(value), "application/json")))
                elif key not in files and value is not None:
                    text = str(value).lower() if isinstance(value, bool) else str(value)
                    fields.append((key, (None, text, "text/plain")))
            return self.send("POST", path, seconds, files=fields)
        return send

    def send(self, method, path, seconds=60, **what):
        try:
            answer = connection.request(method, path, timeout=seconds, headers={"api-subscription-key": self.key},
                                        **what)
        except httpx.ReadTimeout as error:
            raise ReadTimeout(str(error))
        try:
            body = answer.json()
        except ValueError:
            body = answer.text
        if answer.status_code >= 300:
            raise SarvamError(answer.status_code, body)
        return with_dots(body)
