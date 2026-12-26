"""Turns an uploaded file into plain text that the coach can read."""
import time
from pathlib import Path

from voice import MOCK, get_client

TEXT_TYPES = ["txt", "md", "csv", "py"]  # opened directly, which is free
SCAN_TYPES = ["pdf", "docx", "png", "jpg", "jpeg"]  # read by Sarvam, about ₹0.50 a page
FILE_TYPES = TEXT_TYPES + SCAN_TYPES

MAX_MB = 10
MAX_LETTERS = 20_000  # about 8 pages. More would make the coach slow
MAX_WAIT = 120        # seconds


class CannotRead(Exception):
    """The message is shown to the user, so keep it simple."""


def read_file(name, data):
    """File name and bytes in, text out."""
    if Path(name).suffix.lower().lstrip(".") in TEXT_TYPES:
        # Windows sometimes saves text as UTF-16, which starts with these two bytes
        utf16 = data[:2] in (b"\xff\xfe", b"\xfe\xff")
        text = data.decode("utf-16" if utf16 else "utf-8-sig", errors="replace")
    elif MOCK:
        text = "Lab report. Aim: to measure the speed of sound. Result: 34 m/s."
    else:
        text = scan(name, data)
    text = text.strip()
    if not text:
        raise CannotRead(f"I couldn't find any writing in {name}. Try a clearer copy.")
    if len(text) > MAX_LETTERS:
        text = text[:MAX_LETTERS] + "\n[The file is longer, but only this part was read]"
    return text


def scan(name, data):
    """Sarvam Document AI reads print and handwriting. It works in the background,
    so we start a job, then keep asking whether it is done."""
    documents = get_client().doc_ai
    job = documents.parse(
        file=[(name, data)],
        content_type="mixed",  # printed and handwritten
        digital_text=True,     # use the PDF's own text when it has some
        output_format="md",
    )
    give_up_at = time.time() + MAX_WAIT
    while True:
        status = documents.get_status(job_id=job.job_id).status
        if status in ("completed", "partially_completed"):
            break
        if status in ("failed", "rejected"):
            raise CannotRead(f"I couldn't read {name}. Files can have up to 20 pages.")
        if time.time() > give_up_at:
            raise CannotRead(f"{name} is taking too long to read. Try fewer pages.")
        time.sleep(2)

    lines = []
    for document in documents.get_results(job_id=job.job_id).documents:
        for page in document.pages or []:
            blocks = sorted(page.blocks or [], key=lambda block: block.reading_order or 0)
            lines += [block.text for block in blocks if block.text]
    return "\n".join(lines)
