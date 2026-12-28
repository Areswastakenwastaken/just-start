"""Turns an uploaded file into plain text that the coach can read."""
import io
import re
import time
import zipfile
import zlib
from datetime import datetime, timedelta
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


def read_file(name, data, most=None):
    """File name and bytes in, text out. most is how many letters, if not the usual number."""
    most = most or MAX_LETTERS
    if Path(name).suffix.lower().lstrip(".") in TEXT_TYPES:
        # Windows sometimes saves text as UTF-16, which starts with these two bytes
        utf16 = data[:2] in (b"\xff\xfe", b"\xfe\xff")
        if b"\0" in data and not utf16:
            raise CannotRead(f"{name} doesn't look like a text file.")
        try:
            text = data.decode("utf-16" if utf16 else "utf-8-sig")
        except UnicodeDecodeError:  # older Windows programs, such as Excel, use this one
            text = data.decode("cp1252", errors="replace")
    elif name.lower().endswith((".xlsx", ".xls")):
        text = open_excel(name, data)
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
    if len(text) > most:
        text = text[:most] + "\n[The file is longer, but only this part was read]"
    return text


def open_excel(name, data):
    """The first sheet of an Excel file, with a | between the cells. Nothing is sent anywhere."""
    if not data.startswith(b"PK"):  # many banks give a text file and only call it .xls
        text = data.decode("utf-8", errors="replace")
        if "\0" in text or text.count("\ufffd") > 20:
            raise CannotRead(f"{name} is an old kind of Excel file. Open it, save it as CSV, and send me that.")
        return re.sub(r"<[^>]+>", " ", re.sub(r"(?i)</t[dh]>\s*", "|", re.sub(r"(?i)</tr>", "\n", text)))
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as file:
            names = file.namelist()
            sheet = min(one for one in names if re.fullmatch(r"xl/worksheets/sheet\d+\.xml", one))
            if sum(file.getinfo(one).file_size for one in (sheet, "xl/sharedStrings.xml") if one in names) > 50_000_000:
                raise CannotRead(f"{name} is too big to read.")
            page = file.read(sheet).decode("utf-8")
            words = file.read("xl/sharedStrings.xml").decode("utf-8") if "xl/sharedStrings.xml" in names else ""
    except (zipfile.BadZipFile, KeyError, ValueError):
        raise CannotRead(f"I couldn't open {name}. It may be damaged or locked.")
    shared = [unescape("".join(re.findall(r"<t(?: [^>]*)?>([^<]*)</t>", one))) for one in re.findall(r"(?s)<si>(.*?)</si>", words)]
    rows = []
    for row in re.findall(r"(?s)<row[^>]*>(.*?)</row>", page):
        cells = {}
        for letters, about, inside in re.findall(r'(?s)<c r="([A-Z]+)\d+"([^>]*?)(?:/>|>(.*?)</c>)', row):
            value = "".join(re.findall(r"<(?:v|t)(?: [^>]*)?>([^<]*)</(?:v|t)>", inside))
            if 't="s"' in about and value.isdigit() and int(value) < len(shared):
                value = shared[int(value)]
            column = sum((ord(letter) - 64) * 26 ** place for place, letter in enumerate(reversed(letters)))
            cells[column] = unescape(value).replace("|", "/").replace("\n", " ")
        rows.append("|".join(cells.get(column, "") for column in range(1, max(cells, default=0) + 1)))
    return with_dates("\n".join(rows))


def with_dates(text):
    """Excel counts days from 1900, so 46382 is 26 December 2026. Only in the first cells, where statements have it."""
    def day(found):
        return found[1] + f"{datetime(1899, 12, 30) + timedelta(days=int(found[2])):%Y-%m-%d}"
    return re.sub(r"(?m)^((?:[^|\n]{0,12}\|){0,2})(4[4-9]\d{3})(?:\.\d+)?(?=\|)", day, text)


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
