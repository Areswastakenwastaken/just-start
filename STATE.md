# Project state

Last updated: 26 December 2026. Update this file whenever something below changes.
What the app is and how it works: see `CLAUDE.md`. How to run it: see `README.md`.

## Right now

- All the planned features are built, and the app runs locally at http://localhost:8501.
- Going live with a public link is **on hold**.
- The newest change lets people upload files (see below).

## Newest change: file uploads

The answer box has a + button. A file sent before the timer is reference material. A file
sent at the check-in is the user's work, which the coach checks for mistakes.

- Files: `reader.py` (new), `coach.py`, `app.py`
- Tested in practice mode, in a browser, and with real Sarvam on two made-up pages.
- Checking a file takes about 30 seconds, and longer in Hindi.

## Before that: separate history for each visitor

Online, each visitor gets their own fuel and excuses, recognised by a cookie. On your own
computer nothing changes. Fuel now resets at midnight Indian time.

- Files: `store.py`, `app.py`, `.gitignore`, `requirements.txt`, `CLAUDE.md`
- Tested in practice mode and in a real browser, but not on Streamlit's servers.
- Do not put a version from before this change online. In those, all visitors share one
  history, so they could hear about each other's excuses.

## To go live

1. Make sure the change above is on GitHub (`git status` shows if a push is needed).
2. On https://share.streamlit.io, create an app from this repo: branch `main`, file `app.py`.
3. In its Secrets box, set `SARVAM_API_KEY`, `MOCK = "1"` and `TIMER_SECONDS = "300"`.
4. Check the link, including that a refresh keeps your fuel.
5. Set `MOCK = "0"` for real replies. Every visitor then spends the team's credits.

An online restart can still wipe saved history.

## Tested and not tested

| What | Status |
|---|---|
| Full flow with canned replies (`MOCK=1`) | Works |
| Real Sarvam replies, speech and microphone | Worked in the old page design |
| Real replies and microphone in the new design | **Not tested yet** |
| Excuse matching with real Prism | Works on 12 examples |
| Reading files and finding mistakes with real Sarvam | Works on a PDF and a photo-style page |
| Real handwriting and Word files | **Not tested yet** |
| Live link | Not tested yet |

## Decisions

- The app is called **Unstuck**, but the repo stays `just-start`, because that link has
  already been submitted. Do not rename it before judging ends.
- The coach may tease and be strict, but never insults or shames.
- The rocket art is original. It was inspired by krillion.io, with nothing copied.
- The edge of the universe is meant to be very hard to reach: over 20 tasks in one day.

## Ideas for later: more Sarvam products

Not started. Testing the current version comes first.

- Already used: Sarvam 105B and Prism (both through Token Factory), Saaras, Bulbul, Mayura
  and Document AI.
- **Dictate**, "Say your first draft": talk for up to 30 seconds and get clean text to copy.
  Small job, best fit. 0.50 rupees a minute.
- **Content Studio**: dub the demo video into Hindi or Tamil. No code. It could also clone a
  teammate's voice for the coach, with their permission.
- **Voice Agents**, a "Talk it through" button: a live conversation. Big job, about 3.50
  rupees a minute, and it would not know the user's excuses or fuel without extra work.
- **Cowork** does not fit inside the app. Ask on Discord whether using it to plan counts.

## Next steps

1. The whole team tests the current version with real replies. See `TESTING.md`.
2. Go live, when the team is ready.
3. Prepare the demo, and check Discord for the final submission details.
4. Commit something every day: the leaderboard counts daily commits.

Deadline: 12 AM IST on 30 December, so 29 December is the last full day.
