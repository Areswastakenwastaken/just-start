# Testing Unstuck

For teammates testing the app on their own computer with their own Sarvam key.

## With Claude Code

1. Get the project and open its folder in Claude Code. You need Git installed.

       git clone https://github.com/Areswastakenwastaken/just-start.git

2. Paste this as your first message:

   > Read CLAUDE.md, STATE.md and TESTING.md. Then help me set up and test this app, one
   > step at a time. Start with MOCK=1. When it needs my API key, tell me where to put it,
   > but never ask me to paste it here and never open my .env file. Don't change any code
   > or push anything unless I ask. At the end, help me write up what I found.

Claude reads `CLAUDE.md` by itself every time. It explains the app, the files and the rules.
`STATE.md` says what is finished, what is not tested yet and what is planned.

## By hand (Windows, PowerShell)

You need Python 3.10 or newer from https://www.python.org/downloads/.

    cd just-start
    py -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    Copy-Item .env.example .env
    notepad .env
    .\.venv\Scripts\python.exe -m streamlit run app.py --server.address localhost

On a Mac, follow `README.md` instead.

## The .env file

| Line | Practice | Real test |
|---|---|---|
| `SARVAM_API_KEY=` | not used | your own key, from the Sarvam dashboard |
| `MOCK=` | `1` (canned replies, free) | `0` (real replies, uses your credits) |
| `TIMER_SECONDS=` | `10` | `60` for a quick test, `300` for the full five minutes |

- Restart the app after changing this file.
- Never share your key, paste it into a chat or commit it. Git already ignores `.env`.
- Photos and PDFs cost about 0.50 rupees a page. Check your balance on the dashboard.

## What to test

Do the first one in practice mode. The rest need `MOCK=0`.

1. **Practice run.** Go through a whole task. Does every stage work and does the star change?
2. **Voice.** Say what you are avoiding, in your usual mix of languages. Did it hear you
   correctly? Does the coach's voice play?
3. **The plan.** Answer the two follow-up questions honestly, then open "See your plan". Do the
   steps suit your level? At a check-in, say a step is too basic. Does the plan get harder?
4. **Excuses.** Use the same excuse in three separate tasks. Does it tease you on the third?
5. **Getting stuck.** Press "I'm stuck", or say what went wrong at a check-in. Is the advice
   right? Does it try something else if you say it didn't work, then go back to your step?
6. **Say it instead.** During the timer, press "Say it instead of typing" and talk for up to 30
   seconds. Are they still your own words? Try mixing languages, a second recording and Copy.
7. **Strictness.** Skip a step, or ask for a joke. Is it firmer, without being rude?
8. **Being unwell.** Say you are ill. It should be kind straight away.
9. **Language menu.** Switch language in the middle of a task.
10. **A reference file.** With your first message, add an assignment sheet with the + button.
   Does the plan use it?
11. **Your work.** At the check-in, upload work with a mistake in it. Does it find the mistake?
   Does it invent any? Please try **real handwriting**: nobody has yet.
12. **A photo.** At a check-in, send a real photo of a graph, a drawing or your desk. Is it right about
   what it sees? Does it notice something missing?
13. **Your own voice.** On the first page, press "Hear the coach in your own voice" and read the
   sentence. Does it sound like you? Use only your own voice.
14. **Your phone or a small window.** Is anything cut off or covered?

Don't upload private PDFs, because Sarvam keeps those for 45 days. See "Privacy" in the README for the rest.

## Reporting a problem

Open an issue at https://github.com/Areswastakenwastaken/just-start/issues, or message the
team. The repo is public, so leave out your key and anything personal. Include:

- what you did, what you expected and what happened
- `MOCK=0` or `MOCK=1`, the language you used, and your browser
- a screenshot, and any red text from the terminal
