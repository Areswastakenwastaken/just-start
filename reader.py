"""Turns an uploaded file into plain text that the coach can read."""
import io
import re
import time
import zipfile
import zlib
from html import unescape
from pathlib import Path

import budget
from voice import MOCK, get_client

TEXT_TYPES = ["txt", "md", "csv", "py"]  # opened directly, which is free. Word files are opened here too
SCAN_TYPES = ["pdf", "docx", "png", "jpg", "jpeg"]  # Sarvam reads PDFs for about ₹0.50 a page. Photos go to eyes.py
FILE_TYPES = TEXT_TYPES + SCAN_TYPES

MAX_MB = 10
MAX_PAGES = 20  # Sarvam charges for every page
MAX_LETTERS = 20_000  # about 8 pages. More would make the coach slow
MAX_WAIT = 120        # seconds


class CannotRead(Exception):
    """The message is shown to the user, so keep it simple."""


def read_file(name, data):
    """File name and bytes in, text out."""
    if Path(name).suffix.lower().lstrip(".") in TEXT_TYPES:
        # Windows sometimes saves text as UTF-16, which starts with these two bytes
        utf16 = data[:2] in (b"\xff\xfe", b"\xfe\xff")
        if b"\0" in data and not utf16:
            raise CannotRead(f"{name} doesn't look like a text file.")
        try:
            text = data.decode("utf-16" if utf16 else "utf-8-sig")
        except UnicodeDecodeError:  # older Windows programs, such as Excel, use this one
            text = data.decode("cp1252", errors="replace")
    elif name.lower().endswith(".docx"):
        text = open_word(name, data)
    elif MOCK:
        text = "Lab report. Aim: to measure the speed of sound. Result: 34 m/s."
    elif budget.used_up():
        raise CannotRead("Today's real replies are used up, so I can't read this kind of file. "
                         "Please type instead.")
    else:
        text = scan(name, data)
    text = text.strip()
    if not text:
        raise CannotRead(f"I couldn't find any writing in {name}. Try a clearer copy.")
    if len(text) > MAX_LETTERS:
        text = text[:MAX_LETTERS] + "\n[The file is longer, but only this part was read]"
    return text


def open_word(name, data):
    """A Word file is a zip with the text in one XML file, so we can open it here. Nothing is sent anywhere."""
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as file:
            if file.getinfo("word/document.xml").file_size > 50_000_000:
                raise CannotRead(f"{name} is too big to read.")
            page = file.read("word/document.xml").decode("utf-8")
    except (zipfile.BadZipFile, KeyError, UnicodeDecodeError):
        raise CannotRead(f"I couldn't open {name}. It may be damaged or locked.")
    lines = []
    for part in page.split("</w:p>"):  # one paragraph at a time. A tab, a new line or a cell of a table is a space
        pieces = re.finditer(r"<w:t(?: [^>]*)?>([^<]*)</w:t>|<w:(?:tab|br)\b[^>]*/>|</w:tc>", part)
        lines.append(" ".join("".join(piece[1] or " " for piece in pieces).split()))
    return unescape("\n".join(line for line in lines if line))


def count_pages(pdf):
    """Count the pages in a PDF. Newer PDFs hide the list of pages in compressed parts."""
    parts = [pdf]
    for packed in re.findall(rb"/ObjStm.*?stream\r?\n(.*?)endstream", pdf, re.DOTALL):
        try:
            parts.append(zlib.decompressobj().decompress(packed, 20_000_000))
        except zlib.error:
            pass  # locked or damaged, so Sarvam will say what is wrong
    return sum(len(re.findall(rb"/Type\s*/Page(?![a-zA-Z])", part)) for part in parts)


def scan(name, data):
    """Sarvam Document AI reads print and handwriting. It works in the background,
    so we start a job, then keep asking whether it is done."""
    if data.startswith(b"%PDF") and count_pages(data) > MAX_PAGES:
        raise CannotRead(f"{name} has more than {MAX_PAGES} pages. Try only the part you need.")
    documents = get_client().doc_ai
    try:
        job = documents.parse(
            file=[(name, data)],
            content_type="mixed",  # printed and handwritten
            digital_text=True,     # use the PDF's own text when it has some
            output_format="md",
        )
    except Exception as error:
        if getattr(error, "status_code", None) == 400:  # Sarvam refused this file
            raise CannotRead(f"I couldn't open {name}. It may be damaged or empty.")
        raise
    give_up_at = time.time() + MAX_WAIT
    while True:
        status = documents.get_status(job_id=job.job_id).status
        if status in ("completed", "partially_completed"):
            break
        if status in ("failed", "rejected"):
            raise CannotRead(f"I couldn't read {name}. It may be damaged, locked or over 20 pages.")
        if time.time() > give_up_at:
            raise CannotRead(f"{name} is taking too long to read. Try fewer pages.")
        time.sleep(2)

    lines = []
    for document in documents.get_results(job_id=job.job_id).documents:
        budget.add(len(document.pages or []) * budget.READ_PAGE)
        for page in document.pages or []:
            blocks = sorted(page.blocks or [], key=lambda block: block.reading_order or 0)
            lines += [block.text for block in blocks if block.text]
    return "\n".join(lines)
