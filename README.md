<div align="center">

# Unstuck

**You keep putting it off. Unstuck does the first part for you, so that starting is easy.**

Say what's on your mind, in your own language. It makes a start, plans the rest around your day,<br>
and a coach stays with you until it's done.

<img src="docs/star.webp" alt="The coach is a star. It turns from blue to red as you get things done, and ends the day as a black hole" width="760">

*Built with Sarvam AI for the Sarvam Year-End Hackathon, Stop Procrastinating track.*

**[Download for Android or Windows](https://github.com/Areswastakenwastaken/just-start/releases/tag/apps)** and see
[how to get the most out of it](#get-the-app)

[What it does](#what-it-does) · [Why it works](#why-it-works-against-procrastination) · [Sarvam products](#built-with-sarvam) · [Get the app](#get-the-app) · [How it works](#how-it-works)

</div>

## What it does

Hold the star and talk, or type. For example: *"My lab report is due Friday, my room is a mess and I haven't
called my landlord."*

<table>
<tr>
<td width="50%" valign="top"><img src="docs/start.jpg" alt="An outline for a lab report on bees, with a question for each part"> <br><b>It makes the first part.</b> An outline with questions, a message, a speech, or the words for a phone call. You never face an empty page.</td>
<td width="50%" valign="top"><img src="docs/day.jpg" alt="Four things planned for today, each with a time"> <br><b>It plans the rest.</b> Each part gets a time that fits your day and is done before the deadline, in the right order. Miss one, and it moves without scolding.</td>
</tr>
<tr>
<td width="50%" valign="top"><img src="docs/coach.jpg" alt="Step 1 of 6 with a five-minute timer around the star"> <br><b>It coaches you through it.</b> Want company? It asks what's stopping you, makes 5 to 10 small steps at your level, and sits with you for five minutes at a time.</td>
<td width="50%" valign="top"><img src="docs/stuck.jpg" alt="The coach helps someone who can't write the first sentence"> <br><b>It helps when you're stuck.</b> No timer and no scolding, just a way forward. Show it your work and it points out mistakes, but it never does your homework.</td>
</tr>
</table>

It also clears away the small things that pile up:

<table>
<tr>
<td width="50%" valign="top"><img src="docs/catch.jpg" alt="Good news: you got the job, and a reminder to sign the offer letter by 2 January"> <br><b>Catch me up</b> finds what matters in your mail, chats, calendar and task apps, and spots plans that clash. Good news, such as a job offer, comes first.</td>
<td width="50%" valign="top"><img src="docs/explain.jpg" alt="An explanation of how a solar panel works, with a button to save it as a PDF"> <br><b>Explain this</b> makes sense of a confusing letter or any topic. The answer is as long as it needs to be, and you can save it as a PDF.</td>
</tr>
<tr>
<td width="50%" valign="top"><img src="docs/alarm.jpg" alt="Set your alarm for 8:00 AM, because the lab viva is at 9:00 AM"> <br><b>My alarm</b> says when to get up, from when you fall asleep and what waits for you tomorrow.</td>
<td width="50%" valign="top"><img src="docs/goals.jpg" alt="The next small step for running 5 km and for opening a cafe"> <br><b>My goals</b> keeps what you want to reach, and always has the next small step.</td>
</tr>
<tr>
<td width="50%" valign="top"><img src="docs/subs.jpg" alt="Three subscriptions with the total for a month and a year"> <br><b>Subscriptions</b> finds what you pay for again and again, and warns you before each payment.</td>
<td width="50%" valign="top"><img src="docs/scam.jpg" alt="A fake bank message gets a warning and the number of the cybercrime helpline"> <br><b>It warns you about scams.</b> Paste a message that wants your money or a code, and it tells you what gives it away and whom to call.</td>
</tr>
</table>

It also writes messages, sets reminders, keeps a to-do list and finds a meal from what's in your fridge.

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
- **It's careful.** It won't tell you to claim a skill that you don't have, and if someone may be in danger it stops and shows
  real helplines. That message is never written by the AI.

<div align="center"><img src="docs/tamil.jpg" alt="The coach explains in Tamil how rain forms" width="640"></div>

## Built with Sarvam

| Product | What it does here | Where |
|---|---|---|
| **Saaras v4** | Turns speech into text, including mixed languages | `voice.py` |
| **Sarvam 105B** | Makes the first part, plans, coaches, explains, gives help and finds mistakes. It also translates long texts | `fixer.py`, `coach.py`, `everyday.py` |
| **Prism** | Tells struggles from excuses, spots repeated excuses and scams, judges each check-in, puts the steps in order, and checks what Sarvam 105B wrote | `coach.py`, `everyday.py`, `fixer.py`, `inbox.py` |
| **Dictate** | Turns a draft said out loud into clean written text | `voice.py` |
| **Bulbul v3** | Speaks the coach's replies, or the main point of a long one | `voice.py` |
| **Document AI** | Reads uploaded PDFs | `reader.py` |
| **Token Factory** (Gemma 4) | Looks at photos: bills, screenshots, graphs, drawings and rooms | `eyes.py` |
| **Content Studio** (voice cloning) | Lets the coach speak in the user's own voice, with their consent | `voice.py` |
| **Mayura** | Repeats the current line when you change language | `voice.py` |

The models write and judge. Plain Python does the dates, sums and schedules, because those have to be right every time.
Sarvam 105B and Prism run on Sarvam's **Token Factory** too.

## Get the app

**The website is only a taste of it.** Everyone shares the website, so it can't open your mail or your calendar. The app is
yours alone: it can read them, keeps everything on your own device, and on Android it really reminds you.

| | Website | Windows app | Android app |
|---|:---:|:---:|:---:|
| Makes the first part, plans your day, coaches you | ✅ | ✅ | ✅ |
| Explains things, writes messages, warns about scams | ✅ | ✅ | ✅ |
| Finds what matters in a message that you paste or photograph | ✅ | ✅ | ✅ |
| **Reads your mail, calendar, Slack and task apps by itself** | ❌ | ✅ | ✅ |
| **Finds subscriptions in your Gmail receipts** | ❌ | ✅ | ✅ |
| **Reads your SMS and new WhatsApp messages** | ❌ | ❌ | ✅ |
| Reminders | calendar file | calendar file | **on your phone, by itself** |
| My alarm | calendar | calendar | **opens your phone's clock** |
| Your plans and history are kept | in your browser | locked on your PC | on your phone |
| Real replies | shared by all visitors | with your own key | with your own key |

### 1. Install it

**[Open the download page](https://github.com/Areswastakenwastaken/just-start/releases/tag/apps)** and take the file for your device.

**Windows 10 or 11: `Unstuck.exe`**

1. Download it and double-click it. There is nothing to install.
2. If Windows says "Windows protected your PC", press **More info**, then **Run anyway**. It says so because the app isn't
   from the Microsoft Store.

**Android 8 or newer: `Unstuck.apk`**

1. Open the download page on your phone, and download the file.
2. Open the file. If your phone asks, allow your browser to install apps, then press **Install**. If Play Protect warns
   you, choose **More details**, then **Install anyway**.

### 2. Add your key

Unstuck thinks with Sarvam AI, so it needs a key. Make one in the [Sarvam dashboard](https://dashboard.sarvam.ai) under API keys, paste
it on the first page and press **Save and start**. The key stays on your device. Just want to look around? Press **Try it without a
key** for ready-made replies.

### 3. Connect your apps

<div align="center"><img src="docs/connect.jpg" alt="The list of apps that Unstuck can read: Gmail, other mail, calendars, GitHub, GitLab, Trello, Notion and more" width="560"></div>

Open **Connect your apps** on the first page, or later with the gear at the bottom of the sidebar. Start with these two:

| Connect | How |
|---|---|
| **Gmail** | Switch on 2-Step Verification in your Google account, make an [app password](https://myaccount.google.com/apppasswords), and paste it with your address. Some college and work accounts don't allow this |
| **Your calendar** | In Google Calendar on a computer: Settings, your calendar, Integrate calendar, then copy the **Secret address in iCal format**. Outlook, iCloud, Moodle, Canvas and Todoist have such a private link too |

Other mail, GitHub, GitLab, Trello, Notion, Linear and Slack work as well: the app tells you what to do for each. Unstuck can only
read them. It never sends, changes or deletes anything, and you can disconnect them at any time.

**On Android**, open **Catch me up** and press **Check my phone's messages**. Allow SMS and notifications, and switch on Unstuck in the
list that opens, so that it sees new WhatsApp messages. Is that switch grey? Open Settings, Apps, Unstuck, press the three dots,
choose **Allow restricted settings**, and try again.

### 4. Get the most out of it

1. **Tell it everything at once.** Hold the star and say all that's on your mind, in any language. It sorts it out.
2. **Press Catch me up every morning.** It finds the bills, deadlines, clashes and good news, and **Plan all of it** puts them in
   your day.
3. **Tell My alarm when you fall asleep.** In the evening it knows what comes first tomorrow, and when to get up.
4. **Give My goals something big.** Each time, add the next small step to your day.
5. **Give Subscriptions a bank statement** (CSV or Excel). It's read on your device and never sent to Sarvam.
6. **Say so when a plan doesn't fit.** "Not tonight", "I'm away tomorrow" or "make it shorter" is enough.

### Or run the code

This gives you the website version on your own computer. You need Python 3.10 or newer and a Sarvam key.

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

**Worried about credits?** Set `DAILY_LIMIT=100` in `.env`. After about ₹100 of real use in one day, the app then
switches to practice mode until midnight. Without it, there is no limit.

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
| `everyday.py` | Messages, explanations, to-do lists, reminders, meals and scam warnings |
| `inbox.py`, `connect.py`, `apps.py` | "Catch me up": reads mail, calendars, chats and task apps |
| `alarm.py`, `goals.py` | When to get up, and the next small step for each goal |
| `subs.py` | Finds payments that come back |
| `voice.py`, `talk.py` | Speech in, speech out, dictation, translation, and the button on the star |
| `phone.py` | The camera, sharing and the PDF button |
| `pdf.py` | Makes the PDF of a long explanation |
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
