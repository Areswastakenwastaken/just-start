"""Things a phone needs and Streamlit doesn't have: a button for taking a photo, and buttons that
send a message to another app. They are written in JavaScript, like the star in talk.py, and
style.css decides how they look."""
import base64
from types import SimpleNamespace

import streamlit as st

import pdf

# With these, a phone offers its camera, its photos and its files
TYPES = "image/*,.pdf,.docx,.txt"
TABLES = "image/*,.csv,.xlsx,.xls,.txt"  # bank statements

PHOTO_JS = """
const LONGEST = 2000, BIGGEST = 10_000_000;        // pixels, and bytes. Bigger photos only take longer to send

export default function({ parentElement, data, setTriggerValue }) {
  const input = parentElement.querySelector("input"), label = parentElement.querySelector("b");
  const ready = () => { input.disabled = false; label.textContent = data.label; };
  input.accept = data.types; ready();
  input.onchange = async () => {
    const file = input.files[0];
    if (!file) return;
    input.disabled = true; label.textContent = "Sending...";
    try {
      const isPhoto = file.type.startsWith("image/"), small = isPhoto ? await shrink(file) : file;
      if (small.size > BIGGEST) throw new Error("too big");
      setTriggerValue("photo", { name: isPhoto ? "photo.jpg" : file.name, data: await toText(small) });
      setTimeout(ready, 3000);                     // by now the star shows that we are thinking
    } catch {
      input.disabled = false; label.textContent = "That one didn't work. Try another";
    }
    input.value = "";                              // so that they can pick the same one again
  };
  if (input.files[0]) input.onchange();            // they picked one before this was ready
}

async function shrink(file) {
  const photo = new Image();                       // this also turns the photo the right way up
  photo.src = URL.createObjectURL(file);
  await photo.decode();
  const size = Math.min(1, LONGEST / Math.max(photo.naturalWidth, photo.naturalHeight));
  const page = document.createElement("canvas"), draw = page.getContext("2d");
  page.width = photo.naturalWidth * size; page.height = photo.naturalHeight * size;
  draw.fillStyle = "white"; draw.fillRect(0, 0, page.width, page.height);     // or see-through parts turn black
  draw.drawImage(photo, 0, 0, page.width, page.height);
  URL.revokeObjectURL(photo.src);
  return new Promise(done => page.toBlob(done, "image/jpeg", .85));
}

function toText(file) {                            // a file as letters, because that is how it travels to Python
  return new Promise((done, failed) => {
    const reader = new FileReader();
    reader.onload = () => done(reader.result.split(",")[1]); reader.onerror = failed;
    reader.readAsDataURL(file);
  });
}
"""

SEND_JS = """
export default function({ parentElement, data }) {
  const [whatsapp, share, copy] = parentElement.querySelectorAll("button");
  share.hidden = copy.hidden = data.short;
  // The box is read when they tap, because they may have just changed something in it
  const read = () => {
    const all = data.box ? document.querySelector(data.box)?.value ?? "" : data.text;
    const email = all.match(/^Subject: *(.*)\\n+([^]*)/);
    return email ? { title: email[1], text: email[2] } : { title: "", text: all };
  };
  whatsapp.onclick = () => window.open("https://wa.me/?text=" + encodeURIComponent(read().text), "_blank");
  const canShare = navigator.share && !data.email;
  share.textContent = canShare ? "Share" : "Email";
  share.onclick = () => {
    const { title, text } = read();
    if (canShare) navigator.share({ text }).catch(() => {});       // they closed the menu, which is fine
    else location.href = `mailto:?subject=${encodeURIComponent(title)}&body=${encodeURIComponent(text)}`;
  };
  copy.onclick = async () => {
    try { await navigator.clipboard.writeText(read().text); }
    catch {                                        // the newer way only works on https pages
      const box = Object.assign(document.createElement("textarea"), { value: read().text });
      document.body.append(box); box.select(); document.execCommand("copy"); box.remove();
    }
    copy.textContent = "Copied"; setTimeout(() => copy.textContent = "Copy", 2000);
  };
}
"""

# For Indian scripts the browser itself makes the PDF, because it can write all of them. We put a white page next to the app, and
# style.css says that only this page is printed. In the window that opens, they choose "Save as PDF"
PDF_JS = """
export default function({ parentElement, data }) {
  parentElement.querySelector("button").onclick = () => {
    document.getElementById("paper")?.remove();
    const paper = Object.assign(document.createElement("article"), { id: "paper" });
    const add = (kind, text) => paper.append(Object.assign(document.createElement(kind), { textContent: text }));
    add("h1", data.title);
    for (const line of data.text.split("\\n").filter(line => line.trim()))
      if (line.startsWith("# ")) add("h2", line.slice(2));
      else if (line.startsWith("- ")) add("li", line.slice(2));
      else add("p", line);
    add("footer", data.note);
    document.body.append(paper);
    const name = document.title;
    document.title = data.title;                   // this becomes the name of the file
    if (window.Phone) window.Phone.print(data.title); else window.print();
    setTimeout(() => document.title = name, 1000);
  };
}
"""

POCKET_JS = """
export default function({ data, setTriggerValue }) {
  // After sending, a phone's keyboard stays open and covers half of the screen, so close it
  if (matchMedia("(pointer: coarse)").matches && !window.closesKeyboard) {
    window.closesKeyboard = true;                  // the page runs again and again, but once is enough
    const close = event => {
      const box = event.target.closest?.('[data-testid="stChatInput"]');
      if (box && (event.key === "Enter" || event.target.closest('[data-testid="stChatInputSubmitButton"]')))
        setTimeout(() => box.querySelector("textarea").blur(), 150);
    };
    document.addEventListener("keydown", close, true); document.addEventListener("click", close, true);
  }
  for (const [name, items] of Object.entries(data.saved ?? {}))
    try { localStorage.setItem("unstuck." + name, JSON.stringify(items)); } catch {}   // some private windows can't keep anything
}
"""

picker = st.components.v2.component("photo", js=PHOTO_JS, isolate_styles=False, html=(
    '<label class="photo"><span class="icon">photo_camera</span><b></b><input type="file"></label>'))
sender = st.components.v2.component("send", js=SEND_JS, isolate_styles=False, html=(
    '<div class="send"><button>WhatsApp</button><button>Share</button><button>Copy</button></div>'))
paper = st.components.v2.component("pdf", js=PDF_JS, isolate_styles=False, html=(
    '<div class="send"><button><span class="icon">picture_as_pdf</span>Save as PDF</button></div>'))
pocket = st.components.v2.component("pocket", js=POCKET_JS)


def photo_button(label, key, types=TYPES):
    """A big button for the camera. Returns the photo or file they just picked, otherwise None."""
    sent = picker(key=key, data={"label": label, "types": types}, on_photo_change=lambda: None).photo
    return sent and SimpleNamespace(name=sent["name"], getvalue=lambda: base64.b64decode(sent["data"]))


def send_buttons(key, box="", text="", email=False, short=False):
    """Buttons that hand a text to WhatsApp or another app. box says which box on the page to read.
    short shows only the first button."""
    sender(key=key, data={"box": box, "text": text, "email": email, "short": short})


def pdf_button(title, text, note):
    """Turns a long answer into a PDF that they can download. A line that starts with # is a heading, and one with - belongs
    to a list. Our own PDF has only Western letters, so for Hindi and the others the browser prints it."""
    file = pdf.make(title, text, note)
    if file:
        with st.container(key="get_pdf"):
            st.download_button("Download PDF", file, pdf.file_name(title), "application/pdf", icon=":material/picture_as_pdf:",
                               on_click="ignore", width="stretch")
        return
    paper(key="pdf", data={"title": title, "text": text, "note": note})


def keep_in_browser(saved):
    """Online, the visitor's own browser keeps what we know about them. saved is None on your own computer."""
    pocket(key="pocket", data={"saved": saved})
