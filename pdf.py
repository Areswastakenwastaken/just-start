"""Makes a real PDF file of a long explanation, without another package. It only knows Western letters. For Hindi, Tamil and
the others, the browser prints the page instead, see phone.pdf_button()."""
import re

WIDE, HIGH, EDGE = 595, 842, 64  # an A4 page and its margin, in points: 72 points are an inch
# How wide each letter of Helvetica is, from the space to the ~, in thousandths of its size
WIDTHS = [278, 278, 355, 556, 556, 889, 667, 191, 333, 333, 389, 584, 278, 333, 278, 278, *[556] * 10, 278, 278, 584, 584, 584, 556,
          1015, 667, 667, 722, 722, 667, 611, 778, 722, 278, 500, 667, 556, 833, 722, 778, 667, 778, 722, 667, 611, 722, 667, 944,
          667, 667, 611, 278, 278, 278, 469, 556, 333, 556, 556, 500, 556, 556, 278, 556, 556, 222, 222, 500, 222, 833, 556, 556,
          556, 556, 333, 500, 278, 556, 500, 722, 500, 500, 500, 334, 260, 334, 584]
BRACKETS, SAFE = r"([\\()])", r"\\\1"  # these three have a meaning in a PDF
SWAP = {"₹": "Rs ", "→": "->", "←": "<-", "≈": "about ", "≤": "at most ", "≥": "at least ", "−": "-", "\u202f": " ", "\u2011": "-",
        "₂": "2", "₃": "3", "✓": "", "\u200b": ""}


def western(text):
    """The text in letters that this PDF can show, or None if it can't."""
    for old, new in SWAP.items():
        text = text.replace(old, new)
    try:
        text.encode("cp1252")
        return text
    except UnicodeEncodeError:
        return None


def width(text, size, bold):
    letters = sum(WIDTHS[ord(letter) - 32] if 32 <= ord(letter) < 127 else 556 for letter in text)
    return letters * size / 1000 * (1.08 if bold else 1)


def in_lines(text, size, bold, room):
    """Cut a paragraph into lines that fit. Each line is a list of (words, bold), because of the **bold** words in it."""
    lines, used = [[]], 0.0
    for number, piece in enumerate(text.split("**")):
        thick = bold or number % 2 == 1
        if piece[:1] == " " and lines[-1]:  # the space after a bold word
            lines[-1][-1] = (lines[-1][-1][0] + " ", lines[-1][-1][1])
            used += width(" ", size, thick)
        for word in re.findall(r"\S+\s*", piece):
            long = width(word.rstrip(), size, thick)
            if lines[-1] and used + long > room:
                lines.append([])
                used = 0.0
            if lines[-1] and lines[-1][-1][1] == thick:
                lines[-1][-1] = (lines[-1][-1][0] + word, thick)
            else:
                lines[-1].append((word, thick))
            used += width(word, size, thick)
    return lines


def make(title, text, note):
    """Returns the PDF as bytes, or None if it has letters that need the browser. A line that starts with # is a heading,
    and one with - belongs to a list."""
    title, text, note = western(title), western(text), western(note)
    if title is None or text is None or note is None:
        return None
    pages, y = [[]], HIGH - EDGE

    def write(words, size, bold=False, before=0.0, indent=0, grey=False, keep=0, sign="\x95"):
        """Write a paragraph. keep is the room that has to be left under it, so that no heading ends a page."""
        nonlocal y
        lines, y = in_lines(words, size, bold, WIDE - 2 * EDGE - indent), y - before
        for number, line in enumerate(lines):
            if y - size * 1.5 - keep < EDGE:
                pages.append([])
                y = HIGH - EDGE
            y -= size * 1.5
            if indent and not number:
                dot = sign.replace("\x95", r"\225").replace(")", r"\)")  # the dot or the number of a list
                pages[-1].append(f"0.1 g BT /F1 {size} Tf {EDGE + 2} {y:.1f} Td ({dot}) Tj ET")
            shown = " ".join(f"/F{2 if thick else 1} {size} Tf ({re.sub(BRACKETS, SAFE, piece)}) Tj" for piece, thick in line)
            pages[-1].append(f"{'0.4 g' if grey else '0.1 g'} BT {EDGE + indent} {y:.1f} Td {shown} ET")

    write(title, 20, bold=True)
    y -= 10
    pages[-1].append(f"0.1 G 1.2 w {EDGE} {y:.1f} m {WIDE - EDGE} {y:.1f} l S")
    for line in filter(str.strip, text.splitlines()):
        line = line.strip()
        item = re.match(r"(-|\d{1,2}[.)]) +", line)
        if line.startswith("# "):
            write(line[2:].replace("**", ""), 13, bold=True, before=12, keep=34)
        elif item:
            write(line[item.end():], 11, before=3, indent=18, **({} if item[1] == "-" else {"sign": item[1]}))
        else:
            write(line, 11, before=7)
    write(note, 8.5, before=18, grey=True)

    # A PDF is a list of numbered things, and a table at the end that says where in the file each one starts
    things = ["<< /Type /Catalog /Pages 2 0 R >>",
              f"<< /Type /Pages /Count {len(pages)} /Kids [{' '.join(f'{5 + 2 * n} 0 R' for n in range(len(pages)))}] >>",
              "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
              "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>"]
    for number, page in enumerate(pages):
        count = f"0.4 g BT /F1 8.5 Tf {WIDE - EDGE - 30} 36 Td ({number + 1} / {len(pages)}) Tj ET"
        drawn = "\n".join([*page, count])
        things += [f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {WIDE} {HIGH}] /Contents {6 + 2 * number} 0 R "
                   "/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> >>",
                   f"<< /Length {len(drawn.encode('cp1252'))} >>\nstream\n{drawn}\nendstream"]
    file, places = b"%PDF-1.4\n", []
    for number, thing in enumerate(things, 1):
        places.append(len(file))
        file += f"{number} 0 obj\n{thing}\nendobj\n".encode("cp1252")
    table = "".join(f"{place:010d} 00000 n \n" for place in places)
    return file + (f"xref\n0 {len(things) + 1}\n0000000000 65535 f \n{table}trailer\n<< /Size {len(things) + 1} /Root 1 0 R >>\n"
                   f"startxref\n{len(file)}\n%%EOF\n").encode()


def file_name(title):
    return (re.sub(r"[^\w -]", "", title).strip()[:60] or "Unstuck") + ".pdf"
