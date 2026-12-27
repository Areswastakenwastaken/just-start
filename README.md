<div align="center">

# Unstuck

**A voice coach that gets you to start the task you keep avoiding.**

Tell it what you're putting off. It finds out what's stopping you, makes a small plan,<br>
helps when you get stuck, and turns every finished step into rocket fuel.

<img src="docs/launch.webp" alt="The rocket lifts off past Mount Everest after a finished step" width="800">

*Built with Sarvam AI for the Sarvam Year-End Hackathon, Stop Procrastinating track.*

[What it does](#what-it-does) · [Why it's different](#why-its-different) · [Sarvam products](#built-with-sarvam) · [Run it](#run-it) · [How it works](#how-it-works)

</div>

## What it does

1. **You say what you're avoiding**, out loud or typed, in any mix of languages.
2. **It finds out why**, unless you've already said. Too big? Boring? Afraid of doing it badly?
3. **It makes a plan of 5 to 10 steps** at your level, after two quick questions.
4. **You do one step**, with a five-minute timer running. Don't feel like typing? Say your draft
   out loud and get it back as tidy text.
5. **It checks in.** Finished steps fuel your rocket, skipped ones get smaller, and if you're
   stuck it helps you fix the problem first.

| | |
|---|---|
| <img src="docs/plan.jpg" alt="A seven-step plan for an essay on honey bees"> **A plan that fits you.** Tell it a step is too basic and it makes the rest harder. | <img src="docs/stuck.jpg" alt="The coach helps with writing a first sentence"> **Help when you're stuck.** No timer and no scolding, just a way forward. |
| <img src="docs/notes.jpg" alt="Five numbered notes on mistakes in an essay"> **A second pair of eyes.** Upload your work and it points out mistakes. It gives hints and doesn't do the work for you. | <img src="docs/tamil.jpg" alt="The coach asking its question in Tamil"> **Your language.** Switch between 11 languages at any moment, even in the middle of a step. |

## Why it's different

- **It can tell struggling from making excuses.** "I tried but I don't get it" gets patient
  help. "I was watching reels" gets a firmer coach. It must be at least 80% sure before it
  blames you.
- **It remembers your excuses.** The third time you'll "do it after dinner", it will mention it.
- **It starts kind and gets stricter**, but it never insults or shames anyone. If you're ill
  or upset, it's gentle straight away.
- **It's honest.** It won't tell you to put a skill on your CV that you don't have.
- **It can sound like you.** Read one sentence aloud, and the coach talks to you in your own voice.
- **You can just show it.** Send a photo of your graph, drawing or tidied desk, and it checks that
  against the step.
- **Progress feels like something.** Two steps reach the top of Everest and about two whole
  tasks reach Mars. The edge of the universe takes more than 20 tasks in one day.

<div align="center"><img src="docs/space.jpg" alt="The rocket arriving at Saturn" width="640"></div>

## Built with Sarvam

| Product | What it does here | Where |
|---|---|---|
| **Saaras v4** | Turns speech into text, including mixed languages | `voice.py` |
| **Sarvam 105B** | Asks questions, writes the plan, gives help and finds mistakes | `coach.py` |
| **Prism** | Tells struggles from excuses, spots repeated excuses and judges each check-in | `coach.py` |
| **Dictate** | Turns a draft said out loud into clean written text | `voice.py` |
| **Bulbul v3** | Speaks every reply | `voice.py` |
| **Document AI** | Reads uploaded PDFs | `reader.py` |
| **Token Factory** (Gemma 4) | Looks at photos of anything else, such as graphs, drawings and rooms | `eyes.py` |
| **Content Studio** (voice cloning) | Lets the coach speak in the user's own voice, with their consent | `voice.py` |
| **Mayura** | Repeats the current line when you change language | `voice.py` |

Sarvam 105B is the coach's brain. It runs on Sarvam's **Token Factory** too, and so does Prism.

## Run it

You need Python 3.10 or newer and a key from the [Sarvam dashboard](https://dashboard.sarvam.ai).

**Windows (PowerShell)**

```powershell
git clone https://github.com/Areswastakenwastaken/just-start.git
cd just-start
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address localhost
```

**Mac or Linux**

```bash
git clone https://github.com/Areswastakenwastaken/just-start.git
cd just-start
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env    # then open .env and paste in your key
streamlit run app.py --server.address localhost
```

**No key yet?** Set `MOCK=1` in `.env` to try every screen for free with ready-made replies.
Restart the app whenever you change `.env`.

**Worried about credits?** After about ₹100 of real use in one day, the app switches to practice mode
until midnight. Change `DAILY_LIMIT` in `.env` to set your own limit.

## How it works

```mermaid
flowchart LR
    A[Say the task] --> B[What's stopping you?]
    B --> C[Two questions]
    C --> D[Plan]
    D --> E[Timer: one step]
    E --> F[Check-in]
    F -->|done| E
    F -->|skipped: smaller step| E
    F -->|too basic: harder plan| E
    F -->|stuck| G[Fix it together]
    E -->|I'm stuck| G
    E -->|say it instead| I[Draft by voice]
    I --> E
    G -->|fixed: same step| E
    F -->|plan finished| H[Fuel for the rocket]
```

It's a small Python app made with [Streamlit](https://streamlit.io). The rocket trip is drawn
with code, pixel by pixel: there are no image files or game engine behind it.

| File | What's inside |
|---|---|
| `app.py` | The page, the timer and each stage above |
| `coach.py` | What the coach says and how it judges answers |
| `voice.py` | Speech in, speech out, dictation and translation |
| `reader.py` | Turns uploaded files into text |
| `eyes.py` | Looks at photos and says what they show |
| `store.py` | Saved history, excuse counts and fuel |
| `budget.py` | The daily spending limit |
| `rocket.py`, `trip.html` | The places on the trip, and the pixel art that draws it |
| `style.css` | The look of the page |
| `jobs.py` | A separate page that drafts a job application from your CV. You check it and send it yourself: `streamlit run jobs.py` |

**Working on it with us?** [TESTING.md](TESTING.md) has the setup and things to try, and
[STATE.md](STATE.md) has the version history, test results and what's next.

## Good to know

- **It can be wrong.** The coach can miss mistakes or give bad advice, so check anything important.
- **Files:** up to 10 MB and 20 pages. It reads about the first 8 pages. It sees drawings and
  graphs in photos, but not inside PDFs. Recordings can be up to 30 seconds.
- **Privacy:** your tasks, plans and history stay on your own device: in the `Unstuck` folder of your user folder, or
  in your browser if you use the app online. Sarvam's computers do the thinking, so what you say, type and show is
  sent to them. They keep it until the owner of the key chooses "No retention" under Settings, Workspace, Data
  policy. They keep PDFs for 45 days, so a photo is safer. Word files are read on your own computer.
- **Security:** on Windows, your key and everything that is saved are locked with your Windows account.
- **Your voice:** use only your own. You have to read a sentence aloud that says you agree. The app
  forgets the recording when you close the page, and doesn't save the voice in Sarvam's voice library.
- **Fuel runs on honesty**, and distances on the trip are rough averages.
