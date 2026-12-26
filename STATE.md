# Project state

Last updated: 26 December 2026. Update this file whenever something below changes.
What the app is and how it works: see `CLAUDE.md`. How to run it: see `README.md`.

## Right now

- All the planned features are built, and the app runs locally at http://localhost:8501.
- Going live with a public link is **on hold**.
- The newest change gives each visitor a separate history (see below).

## Newest change: separate history for each visitor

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
| Live link | Not tested yet |

## Decisions

- The app is called **Unstuck**, but the repo stays `just-start`, because that link has
  already been submitted. Do not rename it before judging ends.
- The coach may tease and be strict, but never insults or shames.
- The rocket art is original. It was inspired by krillion.io, with nothing copied.
- The edge of the universe is meant to be very hard to reach: over 20 tasks in one day.

## Next steps

1. Try one full task with real replies: set `MOCK=0` and `TIMER_SECONDS=300` in `.env`,
   then restart the app.
2. Go live, when the team is ready.
3. Prepare the demo, and check Discord for the final submission details.
4. Commit something every day: the leaderboard counts daily commits.

Deadline: 12 AM IST on 30 December, so 29 December is the last full day.
