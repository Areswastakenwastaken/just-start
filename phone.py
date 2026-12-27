"""Things a phone needs and Streamlit doesn't have: a button for taking a photo, and buttons that
send a message to another app. They are written in JavaScript, like the star in talk.py, and
style.css decides how they look."""
import base64
from types import SimpleNamespace

import streamlit as st

# With these, a phone offers its camera, its photos and its files
TYPES = "image/*,.pdf,.docx,.txt"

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
  if (!data.keep) return;
  try {
    if (!data.lost) localStorage.setItem(data.name, JSON.stringify(data.items));
    else if (localStorage.getItem(data.name)?.length > 2) setTriggerValue("items", JSON.parse(localStorage.getItem(data.name)));
  } catch {}                                       // some private windows can't keep anything
}
"""

picker = st.components.v2.component("photo", js=PHOTO_JS, isolate_styles=False, html=(
    '<label class="photo"><span class="icon">photo_camera</span><b></b><input type="file"></label>'))
sender = st.components.v2.component("send", js=SEND_JS, isolate_styles=False, html=(
    '<div class="send"><button>WhatsApp</button><button>Share</button><button>Copy</button></div>'))
pocket = st.components.v2.component("pocket", js=POCKET_JS)


def photo_button(label, key):
    """A big button for the camera. Returns the photo or file they just picked, otherwise None."""
    sent = picker(key=key, data={"label": label, "types": TYPES}, on_photo_change=lambda: None).photo
    return sent and SimpleNamespace(name=sent["name"], getvalue=lambda: base64.b64decode(sent["data"]))


def send_buttons(key, box="", text="", email=False, short=False):
    """Buttons that hand a text to WhatsApp or another app. box says which box on the page to read.
    short shows only the first button."""
    sender(key=key, data={"box": box, "text": text, "email": email, "short": short})


def keep_in_pocket(name, items, lost, keep):
    """Online, Streamlit's computers forget our files when they restart. So the phone keeps a copy of
    the lists, and gives it back when ours is lost. Returns that copy, otherwise None."""
    saved = pocket(key=f"pocket_{name}", data={"name": name, "items": items, "lost": lost, "keep": keep},
                   on_items_change=lambda: None).items
    return saved[:100] if isinstance(saved, list) else None
