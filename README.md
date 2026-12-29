<div align="center">

# Unstuck

**You keep putting it off. Unstuck does the first part for you, so that starting is easy.**

Say what's on your mind, in your own language. It makes a start, plans the rest around your day,<br>
and a coach stays with you until it's done.

<img src="docs/star.webp" alt="The coach is a star. It turns from blue to red as you get things done, and ends the day as a black hole" width="760">

*Built with Sarvam AI for the Sarvam Year-End Hackathon, Stop Procrastinating track.*

[What it does](#what-it-does) · [Why it works](#why-it-works-against-procrastination) · [Sarvam products](#built-with-sarvam) · [Get it](#get-it) · [How it works](#how-it-works)

</div>

## What it does

Hold the star and talk, or type. For example: *"My lab report is due Friday, my room is a mess and I haven't
called my landlord."*

| | |
|---|---|
| <img src="docs/start.jpg" alt="A ready-made outline with questions for an essay on bees"> **It makes the first part.** An outline with questions, the message, or the words for a phone call. You never face an empty page. | <img src="docs/day.jpg" alt="Four things planned for today, each with a time"> **It plans the rest.** Each part gets a time that fits your day and is done before the deadline. Miss one, and it moves without scolding. |
| <img src="docs/coach.jpg" alt="Step 1 of 8 with a five-minute timer around the star"> **It coaches you through it.** Want company? It asks what's stopping you, makes 5 to 10 small steps at your level, and sits with you for five minutes at a time. | <img src="docs/stuck.jpg" alt="The coach helps someone who can't write the first sentence"> **It helps when you're stuck.** No timer and no scolding, just a way forward. Show it your work and it points out mistakes, but it never does your homework. |

It also clears away the small things that pile up:

- **Catch me up** finds what matters in your mail, chats, calendar and task apps, and spots plans that clash. Good
  news, such as a job offer, comes first.
- **My alarm** says when to get up, from when you fall asleep and what waits for you tomorrow.
- **My goals** keeps what you want to reach, and always has the next small step.
- **Everyday help** writes a message, explains a confusing letter or any topic (and saves it as a PDF), sets a reminder, keeps a to-do list or finds a meal.
- **Subscriptions** finds what you pay for again and again, and warns you before each payment.

<div align="center"><img src="docs/catch.jpg" alt="Two plans in a group chat that are at the same time" width="49%"> <img src="docs/subs.jpg" alt="Three subscriptions with the total for a month and a year" width="49%"></div>

## Why it works against procrastination

- **Starting is the hard part, so it starts for you.** Other apps give you a list. Unstuck gives you the first piece.
- **It can tell struggling from making excuses.** "I tried but I don't get it" gets patient
  help. "I was watching reels" gets a firmer coach. It must be at least 80% sure before it
  blames you.
- **It remembers your excuses.** The third time you'll "do it after dinner", it will mention it.
- **It starts kind and gets stricter**, but it never insults or shames anyone. If you're ill
  or upset, it's gentle straight away.
- **It speaks your language.** 11 languages, mixed with English if you like, and you can switch in the middle of a step.
  It can even speak in your own voice.
- **You can see your progress.** The coach is a star. It ages as you get things done, and a really good day ends in a
  black hole.
- **It's careful.** It won't tell you to claim a skill that you don't have, it warns you about scams, and if someone may be
  in danger it stops and shows real helplines. That message is never written by the AI.

<div align="center"><img src="docs/tamil.jpg" alt="The plan for the day, with the coach speaking Tamil" width="640"></div>

## Built with Sarvam

| Product | What it does here | Where |
|---|---|---|
| **Saaras v4** | Turns speech into text, including mixed languages | `voice.py` |
| **Sarvam 105B** | Makes the first part, plans, coaches, gives help and finds mistakes | `fixer.py`, `coach.py`, `everyday.py` |
| **Prism** | Tells struggles from excuses, spots repeated excuses, judges each check-in, and checks what Sarvam 105B wrote | `coach.py`, `everyday.py` |
| **Dictate** | Turns a draft said out loud into clean written text | `voice.py` |
| **Bulbul v3** | Speaks every reply | `voice.py` |
| **Document AI** | Reads uploaded PDFs | `reader.py` |
| **Token Factory** (Gemma 4) | Looks at photos: bills, screenshots, graphs, drawings and rooms | `eyes.py` |
| **Content Studio** (voice cloning) | Lets the coach speak in the user's own voice, with their consent | `voice.py` |
| **Mayura** | Repeats the current line when you change language | `voice.py` |

The models write and judge. Plain Python does the dates, sums and schedules, because those have to be right every time.
Sarvam 105B and Prism run on Sarvam's **Token Factory** too.

## Get it

**[Download the Android or Windows app](https://github.com/Areswastakenwastaken/just-start/releases/tag/apps).** The apps can do
more than the website: they can connect to your mail, calendar and task apps (only for reading), and the Android app gives real
reminders and can look in your SMS. Windows and Android warn about apps from outside their store, so you have to allow it.
You need a key from the [Sarvam dashboard](https://dashboard.sarvam.ai), or press "Try it without a key".

### Or run the code

You need Python 3.10 or newer and a Sarvam key.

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
    A[Say what's wrong] --> B[Split it up]
    B --> C[Make the first part]
    B --> D[Plan the rest into your day]
    C --> E[Done, later or change it]
    D --> E
    E -->|coach me instead| F[What's stopping you?]
    F --> G[Plan of small steps]
    G --> H[Timer: one step]
    H --> I[Check-in]
    I -->|done, or a smaller step| H
    I -->|stuck| J[Fix it together]
    J --> H
    E -->|finished| K[The star grows older]
    I -->|finished| K
```

It's a Python app made with [Streamlit](https://streamlit.io). The phone and desktop apps run the same `app.py` with a small
stand-in for Streamlit. The star, the supernova and the black hole are drawn with code: there are no image files behind them.

| File | What's inside |
|---|---|
| `app.py` | The pages, the timer and each stage above |
| `fixer.py` | Splits a problem up, makes the first part and plans the rest |
| `coach.py` | What the coach says and how it judges answers |
| `everyday.py` | Messages, papers, to-do lists, reminders and meals |
| `inbox.py`, `connect.py`, `apps.py` | "Catch me up": reads mail, calendars, chats and task apps |
| `alarm.py`, `goals.py` | When to get up, and the next small step for each goal |
| `subs.py` | Finds payments that come back |
| `voice.py` | Speech in, speech out, dictation and translation |
| `reader.py`, `eyes.py` | Reads files, and looks at photos |
| `store.py`, `safe.py`, `about_you.py` | What it remembers, and how that is locked |
| `budget.py` | The daily spending limit |
| `rocket.py`, `trip.html`, `style.css` | The star's life, the sky, and the look of the page |
| `local/`, `android/` | The desktop and Android apps |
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
- **Connected apps:** it can only read them. It never sends, pays, changes or deletes anything: you do that. They don't work on
  the website. We tested most of them with made-up accounts only.
- **Bank statements** as CSV or Excel are never sent to Sarvam. Photos of them are.
