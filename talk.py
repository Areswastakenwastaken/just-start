"""Push to talk: hold the star and speak, then let go to send. A quick tap starts it too, and
another tap sends it. Streamlit's own recorder needs three clicks, so this is a small one
written in JavaScript. It hands Python a normal WAV recording."""
import base64

import streamlit as st

# An invisible round button on top of the star. trip.html says where the star is.
HTML = '<button type="button" aria-label="Hold to talk"></button><p role="status"></p><i aria-hidden="true">Hold to talk</i>'
CSS = """
button { position: fixed; z-index: 3; left: 50%; top: var(--orb-y, 40vh); width: max(56px, calc(var(--orb-r, 90px) * 2.3));
  aspect-ratio: 1; transform: translate(-50%, -50%); border: 0; border-radius: 50%; background: none; cursor: pointer;
  touch-action: none; user-select: none; -webkit-user-select: none; -webkit-touch-callout: none; }
button:focus-visible { outline: 1px solid #8fa1ae; outline-offset: 6px; }
p, i { position: fixed; z-index: 3; left: 0; right: 0; top: calc(var(--orb-y, 40vh) + var(--orb-r, 90px) * 1.62 + 8px); margin: 0;
  text-align: center; font: 13px Oxanium, sans-serif; letter-spacing: .06em; color: #a9b6c0; pointer-events: none; text-shadow: 0 0 4px #04050a, 0 0 8px #04050a; }
i { font: 15px Oxanium, sans-serif; color: #d5dde4; opacity: 0; transition: opacity .8s; }
i.show { opacity: 1; }
"""
JS = """
const LONGEST = 29000, HOLD = 400;       // thousandths of a second

export default function({ parentElement, setTriggerValue }) {
  const button = parentElement.querySelector("button"), hint = parentElement.querySelector("p");
  const shared = window.unstuck ??= { state: "", level: 0 };       // trip.html reads this
  button.send = text => setTriggerValue("recording", text);
  if (button.ready) return;                                        // the page ran again, but the button is the same
  button.ready = true;
  let recorder = null, wanted = false, downAt = 0, limit = 0;

  // The sign "Hold to talk" comes for a moment, goes, and comes back later. Once they have talked, they know it
  const sign = parentElement.querySelector("i"); let seconds = 0;
  const signClock = setInterval(() => {
    const speaking = [...document.querySelectorAll(".st-key-replay audio")].some(sound => !sound.paused);
    const free = !shared.state && !shared.talked && !speaking && !hint.textContent && !document.body.classList.contains("thinking");
    seconds = free ? seconds + 1 : 0;                              // it waits until everything is quiet
    // It goes between the star and the coach's words, if there is room. The numbers come from trip.html
    const css = getComputedStyle(button), middle = parseFloat(css.getPropertyValue("--orb-y")), size = parseFloat(css.getPropertyValue("--orb-r"));
    const tops = [...document.querySelectorAll(".st-key-coach :is(.note, .line)")].map(e => e.getBoundingClientRect()).filter(e => e.height).map(e => e.top);
    const top = Math.min(middle + size * 1.62 + 8, Math.min(...tops) - 40), room = top > middle + size * .95;
    if (free && room) sign.style.top = top + "px";
    sign.classList.toggle("show", free && room && seconds % 12 >= 1 && seconds % 12 < 5);
  }, 1000);

  const say = text => { hint.textContent = text; };
  const rest = () => { shared.state = ""; shared.level = 0; recorder = null; say(""); };

  async function start() {
    if (recorder || shared.state === "sending") return;
    wanted = true;
    document.querySelector(".st-key-replay audio")?.pause();       // you can talk over the coach
    let mic;
    try {
      mic = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } });
    } catch {
      rest(); say("I can't use your microphone. Allow it in the settings, or type below");
      return;
    }
    if (!wanted) { mic.getTracks().forEach(track => track.stop()); return; }
    const pieces = [];
    recorder = new MediaRecorder(mic);
    recorder.ondataavailable = event => pieces.push(event.data);
    recorder.onstop = async () => {
      mic.getTracks().forEach(track => track.stop());
      clearTimeout(limit); recorder = null; shared.level = 0;
      try {
        shared.state = "sending"; say("");
        button.send(await toWav(new Blob(pieces)));
      } catch { rest(); say("That didn't record. Please try again"); }
    };
    recorder.start(); shared.state = "listening"; shared.talked = true; sign.classList.remove("show");
    limit = setTimeout(stop, LONGEST);
    say(downAt ? "Let go to send" : "Tap to send");
    measure(mic);
  }
  function stop() { wanted = false; if (recorder?.state === "recording") recorder.stop(); }

  function measure(mic) {                  // how loud you are, so the star can follow your voice
    const sound = new AudioContext(), meter = sound.createAnalyser(), wave = new Float32Array(meter.fftSize);
    sound.createMediaStreamSource(mic).connect(meter);
    (function again() {
      if (recorder?.state !== "recording") { sound.close(); return; }
      meter.getFloatTimeDomainData(wave);
      shared.level = Math.min(1, Math.sqrt(wave.reduce((sum, v) => sum + v * v, 0) / wave.length) * 7);
      requestAnimationFrame(again);
    })();
  }

  function down() {
    if (recorder) { stop(); return; }                              // the second tap sends it
    downAt = performance.now(); start();
  }
  function up() {
    if (!downAt) return;
    const held = performance.now() - downAt; downAt = 0;
    if (held > HOLD && recorder) stop();
    else if (recorder) say("Tap to send");                         // it was only a tap, so keep listening
  }
  button.onpointerdown = event => { if (event.button) return; button.setPointerCapture(event.pointerId); down(); };
  button.onpointerup = button.onpointercancel = up;
  button.oncontextmenu = event => event.preventDefault();          // a long press on a phone
  const key = event => event.code === "Space" && !event.repeat && [document.body, button, null].includes(document.activeElement?.shadowRoot?.activeElement ?? document.activeElement);
  const keyDown = event => { if (key(event)) { event.preventDefault(); down(); } }, keyUp = event => { if (event.code === "Space" && downAt) { event.preventDefault(); up(); } };
  document.addEventListener("keydown", keyDown); document.addEventListener("keyup", keyUp);
  rest();
  return () => { stop(); clearInterval(signClock); button.ready = false; document.removeEventListener("keydown", keyDown); document.removeEventListener("keyup", keyUp); };
}

async function toWav(blob) {               // any recording in, 16,000 samples a second out, as base64
  const sound = await new OfflineAudioContext(1, 1, 16000).decodeAudioData(await blob.arrayBuffer());
  const wave = sound.getChannelData(0), file = new DataView(new ArrayBuffer(44 + wave.length * 2));
  const word = (at, text) => [...text].forEach((c, i) => file.setUint8(at + i, c.charCodeAt(0)));
  word(0, "RIFF"); file.setUint32(4, 36 + wave.length * 2, true); word(8, "WAVEfmt ");
  file.setUint32(16, 16, true); file.setUint16(20, 1, true); file.setUint16(22, 1, true);
  file.setUint32(24, 16000, true); file.setUint32(28, 32000, true); file.setUint16(32, 2, true); file.setUint16(34, 16, true);
  word(36, "data"); file.setUint32(40, wave.length * 2, true);
  wave.forEach((v, i) => file.setInt16(44 + i * 2, Math.max(-1, Math.min(1, v)) * 32767, true));
  const bytes = new Uint8Array(file.buffer); let text = "";
  for (let i = 0; i < bytes.length; i += 32768) text += String.fromCharCode(...bytes.subarray(i, i + 32768));
  return btoa(text);
}
"""
star = st.components.v2.component("talk", html=HTML, css=CSS, js=JS)


def listen_to_star():
    """Returns a WAV recording when they have just let go of the star, otherwise None."""
    text = star(key="star", on_recording_change=lambda: None).recording
    return base64.b64decode(text) if text else None
