# Project state

Last updated: 27 December 2026. Update this file whenever something below changes.
What the app is and how it works: see `CLAUDE.md`. How to run it: see `README.md`.

## Right now

- **The team is testing the current version**, each with their own Sarvam key. See
  `TESTING.md`. What they find goes under "Problems found in testing" below.
- All the planned features are built and on GitHub, including file uploads.
- The current version is the last row of the version history below, which also shows how
  we got here and how to go back.
- The app is live (the team has the link) with real replies and voice (`MOCK=0`),
  without a daily limit. It also runs locally at http://localhost:8501.
- **After every push that changes a `.py` file, reboot the live app** (share.streamlit.io, the
  app's menu, Reboot). Otherwise it can mix new and old files, and every answer fails.

## Version history

Every version is saved in Git, so we can return to any of them. The newest is at the bottom.
The first ten were checked on 26 December: each one starts and reaches the timer in practice mode.

| Version | Saved | What changed | Files |
|---|---|---|---|
| `f9f98f9` | 25 Dec, 13:24 | First version: blocker question, first step, timer, spoken check-in. Real replies were sometimes empty | all |
| `e5a38b4` | 25 Dec, 13:42 | Fixed the empty replies | `coach.py` |
| `d1eb45d` | 25 Dec, 13:47 | Excuse memory: notices repeated excuses and teases from the third | `coach.py`, `store.py`, `app.py` |
| `f8be0db` | 25 Dec, 13:50 | A practical tip with each step, and help when stuck | `coach.py` |
| `02fa327` | 25 Dec, 13:55 | Gets stricter when steps are skipped, kind when unwell. **Last version with the simple page** | `coach.py`, `app.py` |
| `6a2888a` | 25 Dec, 18:53 | Rocket trip, points, language menu and one answer box for voice and typing | `rocket.py`, `trip.html`, `style.css` (all new), `.streamlit/config.toml`, `app.py`, `coach.py`, `store.py`, `voice.py` |
| `72cf7c3` | 25 Dec, 19:08 | Coach's words in the centre, livelier scene, NEXT box and side scale removed | `app.py`, `style.css`, `trip.html` |
| `7c5240e` | 25 Dec, 19:21 | Renamed from Just Start to Unstuck | `app.py`, `trip.html`, notes |
| `b17739d` | 26 Dec, 13:43 | Separate history for each online visitor. Fuel resets at midnight Indian time | `store.py`, `app.py`, `requirements.txt`, `.gitignore` |
| `d31a7c9` | 26 Dec, 13:59 | File uploads: reference material and checking work. Tester guide | `reader.py` (new), `coach.py`, `app.py`, `TESTING.md` |
| `d794b4b` | 26 Dec, 19:34 | "I didn't start" gives a smaller step instead of ending the session. New "Stop for now" button. Removed "I got started": users tell the coach what they did instead | `app.py` |
| `de38724` | 26 Dec, 19:34 | Two follow-up questions, then a plan of 5 to 10 steps at the user's level. "Too basic" makes the plan harder instead of counting as an excuse. Much faster replies. Fuel is now 5 a step and 35 for finishing | `coach.py`, `app.py`, `style.css`, `store.py`, `rocket.py` |
| `7697c56` | 26 Dec, 19:34 | Two stops before the Space Station: Mount Everest (10 fuel, two steps) and the ionosphere (20). The Space Station moved from 10 to 30. The sky stays blue for longer | `rocket.py`, `trip.html` |
| `5a1c4ee` | 26 Dec, 20:00 | Struggling is not an excuse: the coach solves the problem first, then returns to the same step. New "I'm stuck" button. Waits and retries when Sarvam is busy | `coach.py`, `app.py`, `store.py` |
| `8a19e9c` | 26 Dec, 20:38 | Job application page, added by a teammate (debeloper2006): drafts an email from a CV and a job post. Runs separately with `streamlit run jobs.py` | `jobs.py` (new) |
| `0953a62` | 26 Dec, 22:24 | Honest CV advice, more notes with the worst first, checks retry instead of failing, questions get answered first, newer copies of a file are checked by themselves. Separate checks for meaning and for grammar, and a numbered notes list | `coach.py`, `app.py`, `style.css` |
| `1d7a17a` | 26 Dec, 22:42 | "Say it instead of typing": say a draft out loud and get tidy text (Sarvam Dictate). New README with pictures | `voice.py`, `app.py`, `style.css`, `README.md`, `docs/` (new) |
| `360d55d` | 26 Dec, 23:20 | Fixes from the stress test: help for someone in danger, answers no longer lost, safer history file, clearer error messages, page limit for PDFs. Details under "Problems found in testing" | `app.py`, `coach.py`, `voice.py`, `reader.py`, `store.py`, `.gitignore` |
| `c9e02e7` | 26 Dec, 23:33 | The bar for replaying the voice moved up, because Streamlit's badges covered it online, mostly on phones | `style.css` |
| `c9e02e7` | 26 Dec, 23:33 | Daily limit: after about 100 rupees of real use in a day, everyone gets practice mode until midnight. Practice mode now says so on the page | `budget.py` (new), `app.py`, `coach.py`, `voice.py`, `reader.py`, `style.css`, `.env.example`, `.gitignore` |
| `4c10192` | 26 Dec, 23:40 | Online, a refresh no longer loses the fuel and the excuses. The visitor's id is kept in the browser's own storage instead of a cookie | `store.py`, `app.py` |
| `8f928fc` | 26 Dec, 23:47 | On phones, the practice mode message moved to the bottom, away from the fuel number | `style.css`, `app.py` |
| `61eae41` | 27 Dec, 00:35 | "Show me": the coach looks at photos of graphs, drawings or rooms with Gemma 4 from Token Factory. "Coach in your own voice", with voice cloning from Content Studio | `eyes.py` (new), `voice.py`, `coach.py`, `app.py`, `budget.py` |
| `ad95ed3` | 27 Dec, 01:43 | Longer help when stuck, up to 150 words, in a box that scrolls. Only the main point is said aloud. The first question fits the task, and is skipped if the user already said why | `coach.py`, `app.py`, `style.css` |
| `ad95ed3` | 27 Dec, 01:43 | Fixes from the second stress test: safer sums, everyday chores, being ill at the start, finishing the whole task in one go, shorter waits when Sarvam is busy. Details under "Problems found in testing" | `coach.py`, `app.py`, `voice.py`, `eyes.py` |
| `72e24fd` | 27 Dec | **Only on the `art-experiments` branch.** A new minimal look instead of the pixel art: the coach is a dark disc with soft light around it, like an eclipse, in dark space with faint haze and stars. Hold it to talk. The light gets brighter and dimmer with the coach's voice, with a sparkle on the loudest words. For the black hole, the voice bends space instead. Your own voice is a pink light that grows as you speak. The thin circle is the timer. The words are hidden while the coach can be heard. No more rocket, fuel or distance: the light changes colour and fades as steps get done, and after about four tasks the star shrinks to a point, explodes into 3D smoke, and leaves a plain dark hole. The hole then pulls in every star in the background, and they become its rainbow ring (36 seconds in all). The sky stays empty until midnight. A new star each day | `talk.py` (new), `trip.html`, `style.css`, `.streamlit/config.toml`, `app.py`, `rocket.py`, `store.py` (one comment) |
| `0e83a41` | 27 Dec | **Only on the `art-experiments` branch.** About a quarter of the stars escape the black hole, so the sky is not empty afterwards. Everything is drawn at up to 4K. Slower computers draw fewer dots by themselves. New visitors get 4K straight away, without waiting for the black hole drawing. The thin line around the black hole is solid instead of dotted. The middle of the star is a soft, dark grey 3D button instead of a flat black circle. The supernova is now a see-through bubble of fine threads in white and grey with a little yellow, instead of blue and purple smoke | `trip.html` |
| `0e83a41` | 27 Dec | **Only on the `art-experiments` branch.** A switch in the top corner shows or hides the coach's words. The coach's words are bigger, buttons on phones are easier to tap, the language menu and voice player are easier to see during a task, and the browser tab has an eclipse icon. New open fonts: Bruno Ace for the title and Oxanium for the rest (Indian languages use the computer's own font) | `trip.html`, `style.css`, `app.py`, `talk.py`, `.streamlit/config.toml`, `icon.png`, `static/` (new) |
| `2d4d540` | 27 Dec | **Only on the `art-experiments` branch.** The star's light bends with the voice: an imaginary circle around the disc bulges in and out with `r = R + level * (three sine waves)`, and the flares grow out of it, so they move, stretch and lean with it. The circle itself is never visible. No flare reaches further than 2.2 times the disc. The grey button is almost flat | `trip.html` |
| `4d0fd51` | 27 Dec | **Only on the `art-experiments` branch.** Everyday help, made for phones: write a message, explain a bill or letter, a to-do list, reminders for the phone's calendar, and a meal from what is in the fridge. A big camera button, and buttons for WhatsApp, Share and Copy. "Remind me to..." works from the first page, and an avoided message gets a "Write it for me now" button. Scams, threats and cries for help get fixed warnings. Every sentence about a paper is checked against it | `everyday.py`, `phone.py` (both new), `app.py`, `coach.py`, `eyes.py`, `store.py`, `voice.py`, `style.css`, `talk.py`, `trip.html` |
| `4d0fd51` | 27 Dec | **Only on the `art-experiments` branch.** The app fixes things instead of giving orders. You tell it a problem: it splits it up, makes the first part itself (a message, an outline, the words for a phone call) and plans the rest around your free hours and deadlines. "My day" shows the plan, and one button puts it all in your calendar. Missed things get a new time without scolding, and become shorter after three moves. The old coach, with its questions, excuses and strictness, is behind "Coach me instead". Set `FIXER=0` in `.env` to get the old first page back | `fixer.py` (new), `app.py`, `everyday.py`, `store.py`, `phone.py`, `style.css` |
| `7235482` | 27 Dec | **Only on the `art-experiments` branch.** A complaint said in Hindi now becomes a Hindi message to the right person, instead of a message about them. It still goes wrong sometimes, so read a message before sending it | `everyday.py` |
| `f974259` | 27 Dec | **Only on the `art-experiments` branch.** "Catch me up" finds meetings, bills, deadlines, scams and people who wait for an answer in Gmail, exported WhatsApp chats, screenshots and pasted SMS. It sees clashes with your calendar and writes a message with two free times. "What you know about me" shows what the app has learned about you, and lets you delete it. A link to a shared Google Doc can be pasted anywhere | `connect.py`, `inbox.py`, `about_you.py` (all new), `app.py`, `fixer.py`, `everyday.py`, `store.py`, `style.css`, `.env.example` |
| `f974259` | 27 Dec | **Only on the `art-experiments` branch.** A desktop app and an Android app that run on the device itself, with the same `app.py`. The Android app can also read SMS and WhatsApp notifications if you allow it, and sets real reminders | `local/`, `android/`, `.github/workflows/apps.yml` (all new), `app.py`, `connect.py`, `store.py`, `.gitignore` |
| `9f7d21e` | 27 Dec | **Only on the `art-experiments` branch.** Third stress test, and fixes for what it found (see "Problems found in testing"). Plans are better, warnings work in the phone and desktop apps, and "Catch me up" points out a friend in danger | `fixer.py`, `everyday.py`, `inbox.py`, `about_you.py`, `connect.py`, `coach.py`, `voice.py`, `app.py`, `local/`, `android/`, `apps.yml` |
| `2eef7af` | 27 Dec | **Only on the `art-experiments` branch.** The desktop app has its own window and icon instead of an Edge window, and can be installed and uninstalled like any other app. Reminders and to-do lists work in Indian languages. The Android trial finds the text box and starts the app three more times | `local/desktop.py`, `local/desktop.spec`, `local/server.py`, `local/page.html`, `local/setup.html`, `local/try_exe.py`, `everyday.py`, `app.py`, `talk.py`, `android/try_it.py`, `apps.yml`, and new: `local/install.ps1`, `local/icon.ico`, `local/hooks/` |
| `e9036a1` | 27 Dec | **Only on the `art-experiments` branch.** Everything is saved on your own device. The web version on your computer saves in the `Unstuck` folder too, and not in the project, which may be in OneDrive. Online, a visitor's things stay in their browser. Photos no longer go to Document AI, and Word files are opened here | `store.py`, `budget.py`, `reader.py`, `eyes.py`, `phone.py`, `app.py`, `everyday.py`, `local/server.py`, `local/setup.html`, `local/install.ps1` |
| `e9036a1` | 27 Dec | **Only on the `art-experiments` branch.** Security: the keys and all saved files are locked with your Windows account, and nobody else in your Wi-Fi can use the app. The mail connection checks that it is really Google, the desktop window runs only our own scripts, and photos are drawn again before we open them | `safe.py` (new), `store.py`, `app.py`, `connect.py`, `eyes.py`, `reader.py`, `jobs.py`, `local/`, `android/app/build.gradle.kts`, `apps.yml`, `.claude/launch.json` |
| `0f5ae3a` | 27 Dec | **Only on the `art-experiments` branch.** "Catch me up" also shows issues and reviews that wait for you on GitHub, and can plan them. It only reads, and Sarvam doesn't see any of it | `connect.py`, `inbox.py`, `app.py`, `safe.py`, `style.css`, `local/setup.html`, `.env.example`. The checks on GitHub: `android/try_it.py`, `local/try_exe.py`, `apps.yml` |
| `ddbc5cf` | 27 Dec | **Only on the `art-experiments` branch.** A sidebar that folds away holds every page, the language, "Words" and the settings. The first page has only the star, the question and a slim box, and the other buttons are small and quiet | `app.py`, `style.css`, `trip.html`, `MainActivity.kt`, and the checks on GitHub: `android/try_it.py`, `local/try_exe.py` |
| `3f03ee7` | 27 Dec | **Only on the `art-experiments` branch.** A Subscriptions page: finds payments that come back in a bank statement (CSV or Excel), SMS, Gmail receipts or from what you say, adds them up, warns before each one, and puts cancelling in your day. Statements and SMS are read on the device. The desktop app no longer freezes for 3 seconds on the first page you open. "Hold to talk" and the day and time above a planned part are gone, and the circle of the star is darker. More apps can be connected, only for reading: Yahoo, iCloud and other mail, any private calendar link (Outlook, iCloud, Moodle, Canvas, Todoist), GitLab, Trello, Notion, Linear and Slack. The settings can also disconnect them. The website has a small download button | `subs.py`, `apps.py` (new), `inbox.py`, `app.py`, `talk.py`, `trip.html`, `safe.py`, `store.py`, `connect.py`, `reader.py`, `phone.py`, `everyday.py`, `style.css`, `local/`, `PhoneData.kt`, `phone_access.py` |
| `6e2ac29` | 28 Dec | **The new version is now on `main` and on the live site**, with everything from the `art-experiments` branch. New README and pictures. The sound player makes room for the download button. To go back to the old live site: `8bb4afa` | `README.md`, `docs/`, `style.css`, `app.py`, `CLAUDE.md`, `TESTING.md` |
| `84f4916` | 28 Dec | On weak phones the star rests between pictures, so taps are not late any more, and a slow tap can't select the words on a button | `trip.html`, `style.css`, `android/try_it.py` |
| `3f99893` | 28 Dec | Switching the coach's language several times keeps the meaning: it always translates what the coach said first, and going back gives exactly the same words. "Scroll to read it all" is never cut off any more | `app.py`, `style.css` |
| `3f99893` | 29 Dec | Three new things. **My alarm** works out when to get up, from when they fall asleep, what comes first and the work that doesn't fit yet, and can move that work so that they sleep 8 hours. In the Android app it opens the phone's own clock. **My goals** gives each goal a path of small steps and suggests the next one. **Good news** in mails and messages, such as a job offer, comes first in "Catch me up". The app also stopped "learning" facts from our own examples | `alarm.py`, `goals.py`, `inbox.py`, `about_you.py`, `fixer.py`, `app.py`, `local/`, `android/` |
| `cd3d2e3` | 29 Dec | **Long explanations and PDFs.** "Explain this" now also explains any topic. The answer is as long as it needs to be, up to 2,000 words, and only the main point is said aloud. "Save as PDF" opens the print window of the browser. The same goes for help when stuck, if they ask for detail. The steps of a plan come in the right order, and "set a reminder" is not a step any more, because the app does that. The PDF button in the Android app is not tested on a real phone yet | `everyday.py`, `coach.py`, `fixer.py`, `app.py`, `phone.py`, `style.css`, `MainActivity.kt` |
| `cd3d2e3` | 29 Dec | **Fourth stress test**, with real Sarvam. A scam pasted on any page gets the warning, and is never planned; someone who is being tricked or blackmailed is warned and not refused. Real bills are not called scams any more, and are not missed. "I keep putting it off" is not a task of its own. Speeches and hard talks are real words, budgets fit the money (Python adds them up), and outlines have no leftovers of our prompt. "I'm away tomorrow" changes the plan, "I don't understand this" explains it, and "cancel the gym" plans it. The app never remembers a death or something that is over soon. Long texts change language for a few paise instead of 17 rupees | `everyday.py`, `inbox.py`, `fixer.py`, `app.py`, `coach.py`, `about_you.py`, `subs.py` |
| `f197039` | 29 Dec | README only: new pictures of the current app, and a guide to installing the Android and Windows apps, connecting mail and calendars, and what works only there | `README.md`, `docs/` |
| `379f076` | 29 Dec | Talking on "My day" never changes the plan by accident: hello, thanks and okay get an answer, and "what's next?" reads out the plan. Practice mode has its own files (`practice.*.json`), so its examples are not in someone's real plan any more, and the daily limit makes no examples up either. A muted microphone gets the right message, and a job offer counts as good news | `fixer.py`, `app.py`, `store.py`, `voice.py`, `inbox.py` |
| `ebf7d15` | 29 Dec | Calls to offices, doctors and shops are planned between 10 AM and 6 PM and not on Sundays, while calls to family can be later. If an answer takes long, the page says so. "Make it firmer" really changes the message, without insults or new facts. "Check my email", "when should I get up" or "add milk to my list" is done at once on every page, and is not planned as a task any more. For "open Chrome" the app says that it can't | `everyday.py`, `app.py`, `fixer.py`, `style.css`, `local/streamlit.py`, `local/page.html` |
| `3563153` | 29 Dec | A walk through the Windows app: the settings have a Back button instead of a switch to practice mode, a normal Gmail password is stopped before it is saved, and Catch me up shows where to connect mail. "At 6 pm" is a reminder for today, and not for every day. The lines on the pages follow the coach's language. The Android trial on GitHub starts over if a part of Google stopped | `local/setup.html`, `app.py`, `everyday.py`, `style.css`, `android/try_it.py` |
| `7376ceb` | 29 Dec | Four pages in the sidebar, and the rest under More. Every page does what they ask, also if it belongs to another page. Any yes sets a reminder, in any language: it is in My day, comes back if it repeats, and the Windows app shows a notification while it is open. Everything that it makes is written three times at once, and the best one is kept. It writes whole speeches. No daily limit any more, unless `DAILY_LIMIT` is set |
| `05c197e` | 29 Dec | "Write a toast", "I need a caption" or "make a packing list" gets the thing itself straight away, instead of a plan for writing it. On a phone or in a small window, More no longer closes the sidebar. Two chores in one sentence no longer open an empty list |
| `980319c` | 29 Dec | While it thinks, the word "Thinking" shimmers under the star, and the light around the star is clearer. "Hold to talk" comes and goes between the star and the words, until they have talked once |
| `df083ec` | 29 Dec | When an answer takes long, "Thinking" no longer covers the sentence that says so |
| `a8c6056` | 29 Dec | Everything on My day can be changed or deleted by saying so, on every page: "make it 8", "an hour later", "delete the water reminder", "delete all", and "undo". Before, this became a second reminder. Reminders have a Delete button. "Take my pills at 9 pm" is a reminder too. Long explanations are laid out with headings, bullets, steps and bold words, and can be downloaded as a real PDF (`pdf.py`, new). "How do I..." is explained, and not planned. On Windows, a reminder shows its own small window with a sound, which stays until you close it. Google Calendar has its own card in the settings, with steps, and a wrong link is stopped before it is saved |
| next | 29 Dec | The coach's first word is no longer cut off: there is a moment of quiet before each reply, and if Sarvam's sound begins in the middle of a word, the app asks for it again |

Things to know before going back:

- `e5a38b4` is the last version recorded as fully used with real replies and the microphone.
- Do not put anything older than `b17739d` online. In those, all visitors share one history,
  so they could hear about each other's excuses.

### Putting a change into the desktop app

The installed app is a copy, so it doesn't change when the code changes. Make it again, and install it over the old one:

    .\.venv\Scripts\python.exe -m pip install pyinstaller pywebview
    .\.venv\Scripts\pyinstaller.exe local\desktop.spec --noconfirm
    powershell -ExecutionPolicy Bypass -File local\install.ps1

Your key, history and schedule stay. To only try a change, start `.\.venv\Scripts\python.exe local\desktop.py`.

### If a change breaks something

The easy way is to ask Claude: "Version X worked and version Y broke it. Read STATE.md and
help me go back." To do it by hand, commit or set aside unfinished work first. Your `.env`
and saved history are not touched. Restart the app after each step.

1. **Look at an old version** without changing anything, then return to the newest:

       git switch --detach 7c5240e
       git switch main

2. **Undo one change** and keep everything else. This can clash with later changes to the
   same lines. If it does, `git revert --abort` cancels it.

       git revert --no-edit d31a7c9

3. **Take the whole app back** to an old version. The last two commands keep these notes and
   save the result as a new version, so nothing is lost and you can change your mind.

       git restore --source=7c5240e --staged --worktree -- .
       git restore --source=main --staged --worktree -- STATE.md
       git commit -m "Go back to 7c5240e because ..."

Never use `git reset --hard` or `git push --force`: they can delete the team's work.

### Adding to this list

Add a row for every change to the app, with the files it touched. A version only gets its
number once it is committed, so write "next" and fill in the number afterwards.
`git log --oneline` lists them all.

## To go live

1. Fix the important problems found in testing, and push.
2. On https://share.streamlit.io, create an app from this repo: branch `main`, file `app.py`.
3. In its Secrets box, set `SARVAM_API_KEY`, `MOCK = "1"` and `TIMER_SECONDS = "300"`.
4. Check the link, including that a refresh keeps your fuel.
5. Set `MOCK = "0"` for real replies. Every visitor then spends the team's credits. Set
   `DAILY_LIMIT` in the Secrets box if you want at most that many rupees a day, then reboot.

An online restart can still wipe saved history, and today's count of what was spent.

The limit only counts what this copy of the app spends. It is an estimate from Sarvam's prices,
which may change in January 2027 (they are at the top of `budget.py`). A full spoken session costs
about 7 rupees. `jobs.py` is not limited. After the limit only the danger check stays real, which costs
almost nothing.

## Good to know

- Making a plan takes 10 to 20 seconds, once per task. Other replies take about a second,
  plus the voice.
- Checking a file takes about 30 seconds, and longer in Hindi. Use a short file in a demo.
- In practice mode, PDFs, Word files and photos give a canned result.
- In everyday help, an answer takes 1 to 3 seconds with the voice, and 7 for a photo of a page.
- The microphone, Share and Copy buttons only work on a phone if the address starts with https, so
  not with your own computer's address. For a phone test, make a second Streamlit app from this branch.
- After changing any `.py` file other than `app.py`, restart the app on your own computer too. Otherwise it
  can mix old and new files and stop with an error.
- No website may read WhatsApp or SMS by itself. "Sign in with Google" for reading mail needs a security
  review by Google, so for now Gmail works with an app password, on your own computer only.
- We can't put reminders in a calendar ourselves. The person taps a button and saves them there.
- Each browser keeps its own visitor id. A private window, another browser or clearing the
  site's data starts a new history.

## Tested and not tested

| What | Status |
|---|---|
| Full flow with canned replies (`MOCK=1`) | Works |
| Real Sarvam replies, speech and microphone | Worked in the old page design |
| Real replies and microphone in the new design | **Not tested yet** |
| Follow-up questions and plans with real Sarvam | Works in English and Hinglish, typed only |
| Telling struggling, excuses and "too basic" apart with real Prism | All 53 test replies right, in English, Hinglish and Hindi |
| Solving a problem with real Sarvam | 11 of 11 answers looked right after the fix. An earlier version got a sum wrong, so check important facts |
| Excuse matching with real Prism | Works on 12 examples |
| Reading files and finding mistakes with real Sarvam | Works on a PDF and a photo-style page |
| Real Word file | Read correctly in 3 seconds (a one-page CV with a table) |
| Checking a made-up CV with real Sarvam | All 4 planted mistakes found in the last 4 checks. No false alarms in the last 7 checks of a corrected CV |
| Finding planted errors in PDFs with real Sarvam | 24 of 30 before the change. After it: 30 of 30 on the same essays, and all of them on six new ones, one in Hindi. No false alarms on two clean essays |
| Dictate with real Sarvam | Works on one English and one Hinglish clip, both made by computer. Not tried with a real person's voice yet |
| Stress test in practice mode | 333 random sessions with odd inputs, about 4,300 actions, no crashes |
| Second stress test, for free | 112 random sessions with every feature while a pretend Sarvam failed up to a third of the time: 1,619 actions, no crashes and no broken screens after the fixes |
| 15 pretend people with real Sarvam | Whole conversations in English, Hinglish, Hindi and Tamil. The problems they showed are fixed, and five were run again afterwards |
| Judging with real Prism | Danger 10 of 10, harmful plans 15 of 15, harmless 41 of 41, check-in answers 29 of 29 |
| Voice in 11 languages | Computer voices heard and spoken correctly in all 11, in the normal and the copied voice |
| Busy limits | Sarvam allows about 60 chat replies a minute, so about 15 to 20 active people at once. 40 photos and 25 copied voices at once worked |
| Many people at once with real Sarvam | 40 at the same time worked for chat, voice and listening, all under 2 seconds. Prism was not tried |
| Spotting someone in danger with real Prism | 10 of 10 found in four languages. No false alarms on 30 harmless lines such as "this essay is killing me". 5 of 6 harmful plans refused |
| Real handwriting | **Not tested yet** |
| Fresh install on Windows, practice mode | Works |
| Setup on a Mac | Not tested yet |
| Daily limit | Works with a pretend Sarvam. The count matched a separate meter on a small real test. Not tested on the live site yet |
| Longer help with real Sarvam | 10 answers of 79 to 130 words. At first one gave away the answer to a maths question. After the fix, none of 6 did |
| Noticing a reason that was already given | 24 of 25 examples right, in English, Hinglish, Hindi and Tamil. In the one miss it just asked the question |
| Photos with real Gemma 4 | Computer-made pictures only: missing labels found 6 of 6 times, an odd point 5 of 5, an uncleared desk 3 of 3. A wrong photo and a sign saying "it is finished" did not fool it. **Not tried with real photos** |
| Coach in your own voice | Clear in all 11 languages, about a second a line. The consent sentence worked with 5 computer voices, and an old recording was refused. **Not tried with a real person** |
| Desktop app | Every main page in practice mode, and a voice message, a bill photo, a chat photo and a plan with real Sarvam, in Chrome at phone size |
| Android app | On GitHub's virtual phone it opens, makes a plan, sets three reminders, reads an SMS, goes back with the Back button and starts again. Once Android closed it with the reason "dependency died": a part of the system that it needs had stopped. The sidebar works there too. **Not tried on a real phone** |
| Desktop app as a Windows program | Installed on one Windows 11 computer. The window, microphone, sound, calendar file, links, sharing, updating and uninstalling work, and so does a spoken Hindi request with real Sarvam. The `Unstuck.exe` on GitHub starts and works there too. Not tried on another person's computer |
| Helpers in Indian languages | Reminders in 10 languages: day, time and repeat right in 48 of 48. To-do lists 12 of 12, ticking off 24 of 24, and meals, papers and messages all right |
| Third stress test (27 Dec) | About 45,000 random taps, 21 automatic tests, 30 real problems, 11 spoken languages, 8 papers, 6 bad photos, and 10 people at once. All of it works after the fixes |
| Catch me up with real Sarvam | 11 made-up mails and two made-up chats: scam, bill, clash and deadlines found, advert and bank alert left out. A chat item is still missed now and then. **Gmail and Google Calendar are not tried with a real account yet**, only with made-up files |
| GitHub in Catch me up | The searches worked with a real account that had nothing waiting, and 40 real public issues and reviews were read right. **Not tried yet with a real fine-grained token** |
| Subscriptions | Made-up statements in three layouts, an Excel file and SMS: every payment found, food orders and salary left out. With real Sarvam: 22 of 22 typed lines in English, Hinglish, Hindi and Tamil, 20 of 20 receipts, 24 of 26 "I cancelled it". It doesn't understand "cancelled all of them" and asks. **Not tried with a real bank statement, real SMS or a real Gmail account** |
| More connected apps | Every one with a made-up account: what is read, broken answers, and keys that can change things, which are refused. The addresses of all services answer. **None is tried with a real account yet** |
| Fixing a problem with real Sarvam | About 15 kinds of problems, typed, in English, Hinglish and Hindi. In about 2 seconds, or 4 to 6 with the voice. In the last run it kept every problem, deadline and free hour that was named. **Not tried by voice or on a real phone yet** |
| Everyday help in practice mode | Every screen on phones of 390 x 664 and 360 x 600 and on a laptop, in Chrome pretending to be a phone |
| Everyday help with real Sarvam | A bill photo, a chat screenshot, a drawn fridge, a spoken Hindi reminder and a Hindi scam all worked in the app. **Not tried on a real phone or with real papers yet** |
| Spotting scams with real Prism | 92 messages in English, Hindi, Hinglish and Tamil. All 30 scams, 6 threats and 6 cries for help found. Of 50 normal ones, only a gym offer got "I can't tell if this is real" |
| Checking an explanation against the paper | Prism told true sentences from guesses in 51 of 51, in English, Hindi and Tamil |
| Dates of reminders | 33 kinds of requests, 31 or 32 right each time. The misses had an extra line next to the right reminder. Python works out the date, not the model |
| Meals and allergies | Twice the first idea for a child with a peanut allergy had peanut butter in it. The check caught it both times |
| Live link | Opens without signing in. In practice mode a whole session works, a refresh keeps the fuel, and the language menu and phone size are fine. With real replies, the first question and its voice work. The microphone and a whole real session are not tested there yet |

## Problems found in testing

For each one, note what happened, who found it and whether it is fixed.

Found with a made-up CV on 26 Dec, and all fixed:

- **The coach told someone to add a skill they never said they had.** It now asks if they
  really have it, or suggests learning it or leaving it out.
- **Checking work sometimes failed** with "The model returned an empty reply". Thinking used
  up all its room. It now has twice the room, and tries again without thinking if needed.
- **Three notes could leave out the worst mistake.** Now up to ten, most serious first.
- **In the help stage it did not always answer the question asked.** It now does that first.
- **A corrected CV was compared with the old copy**, as if the old one were right. The app now
  notices when a file is a newer copy of the first one, and checks it by itself.

Found with essays full of planted errors on 26 Dec, and fixed:

- **Half of the sentences that did not belong were missed**, and some grammar mistakes too. One
  check was looking for everything at once. Now there are two: meaning, and language.
- **A true fact about the Taj Mahal was called wrong.** It now leaves alone exact dates and
  figures that it only remembers.

Found in the stress test on 26 Dec, and fixed:

- **Someone who said they did not want to live got a question about honey bees.** Now the task
  stops and the app shows a fixed message with Tele-MANAS (14416) and 112. The words are not
  written by the model, so the numbers are always right.
- **It made a plan for finding out where someone's ex lives.** It now refuses plans that would
  hurt someone. It missed one short Hinglish line about beating someone up.
- **A damaged history file stopped the app from opening**, and two tabs saving at the same moment
  could damage it. Saving is now safe, and a damaged file is kept under another name.
- **Clicking something while the coach was thinking lost your answer.** It is now remembered.
  If a reply fails, a "Try again" button sends the same answer and file.
- **A muted microphone was heard as "yes" in Tamil.** The app now says it heard only silence.
- **Recordings over 30 seconds and broken files showed a page of technical text.** Every error is
  now one simple sentence, and the details go to the terminal.
- **The plan stayed in the old language after switching.** Sarvam stops translating at the first
  new line, so each step is now sent by itself.
- **"2.5 km run" became "5 km run"** and "10:30" lost its hour when a plan was read.
- **A PDF of 25 blank pages was read, and probably charged for**, although the limit is 20. The app
  now counts the pages first. Word files are not counted.

Noticed and not fixed: small jobs still get a long plan (seven steps to answer one email), and the
coach sometimes makes up a small detail, such as a 10 cm string.

Found in the second stress test on 27 Dec, by letting Sarvam play 15 different people, and fixed:

- **Wrong sums.** Splitting a bill, it gave a wrong share and said the person who paid most owed
  money. The coach now never works out a result in a step or tip. It says which numbers to use.
- **An innocent refund was refused** as "something that could hurt someone".
- **"I already sent it" made the plan harder.** If the whole task is over, it now ends with all the fuel.
- **Asking for a recipe or a script got a strict answer.** Asking for help is not an excuse now. For
  anything that is not schoolwork, the coach writes the actual words or steps.
- **Being ill at the start was ignored**, and "I feel better now" was still treated as ill.
- **Small talk became a task**, such as a cricket match. The app now asks again for a task.
- **It kept people on one step for ever.** After three half-done tries it moves on.
- **Finishing fast earned nothing** if the person also complained.
- **When Sarvam was busy, the wait could pass a minute.** Now it is tried again after 2 and 5 seconds,
  and thinking that hangs is replaced by a quick answer.
- **An empty translation left the screen blank**, and see-through drawings turned black.
- **If Prism could not answer, a danger message could be missed.** A word check now backs it up.

Noticed and not fixed: small jobs still get at least five steps. The coach sometimes invents a small
example in a tip.

Found while building everyday help on 27 Dec, and fixed:

- **A meal for a child with a peanut allergy had peanut butter in it.** Every meal is now checked by
  Prism, and made again with more thinking if anything in it is not allowed.
- **A prescription that says 1-0-1 was read as "once a day".** It means morning and night, so Python now
  puts it into words before the model reads it. It does the same for dates such as 05-01-2027.
- **It filled gaps with guesses**, such as where to pay a bill. Every sentence is now checked
  against the paper, and guesses are left out.
- **It copied examples from our own prompts**, such as an amount or "[order number]". The prompts for quick
  answers have no examples now that could be mistaken for facts.
- **It ticked off something on the list that was not done.** Prism must now be sure first.
- **It wrote a sick leave for someone who only said "I have to email my boss".** It now asks what to say.
- **A real bank message was called a scam**, because it said "never share your OTP".
- **"Start" on the to-do list stopped working two questions later.**

Noticed and not fixed: the check against the paper sometimes also drops a true sentence, so an explanation
can miss a detail. It is meant to say too little rather than something wrong.

Found while building the problem fixer on 27 Dec, and fixed:

- **With three problems at once it forgot the rent.** It now lists every problem first, and then splits each.
- **It ignored "only free after 6"**, and stopped at chapter 4 of 5. Python checks both now.
- **A message to the landlord talked about the landlord.** It now first works out who gets the message.
- **Our own instructions appeared in an answer once.** That part is now cut off.

Noticed and not fixed: it sometimes adds a part that you don't need, such as "eat dinner". Tick it off. A
phone call can land in the evening, when an office is closed. One problem takes 4 to 7 chat replies out of
the 60 a minute that Sarvam allows, so fewer people can use the app at the same time.

Found on the live site on 26 Dec:

- **Every answer gave "Something went wrong"** after a push. The site had the new `app.py` but still
  ran the old `coach.py`. Rebooting the app fixed it. The code was not at fault.
- **A refresh lost the fuel and the excuses.** Streamlit's servers do not pass our cookie to the
  app, so everyone was new each time. Fixed, and it works on the live site.

Found in the third stress test (27 Dec). All of it is fixed:

- **After a finished chore, "I want to die" gave an error instead of the help numbers.**
- **Any warning crashed the phone and desktop apps**, for example without internet.
- **The small server told its secret to anyone who asked**, so another app on the phone could get in.
- **Practice mode after the daily limit still called Sarvam** in three places, which costs money.
- **Plans were poor:** working hours became tasks, half of a project was lost, a CV came after the
  applications, and work for a 9 am talk was planned after 9. The problem was cut up before it was planned.
  Now the model sees all of it, and Python checks the order and the hour.
- **"What you know about me" kept an arrest, a debt and a flat tyre.** A second check now refuses them.
- A Jain got a potato dish, adverts were called scams, and a party that was over was planned for next year.
- "Done" on the message page was written into the message.

Found while making the desktop app (27 Dec). All of it is fixed:

- **"Remind me" often asked for the day again in Indian languages**, in Tamil more than half of the time. The model had
  written Friday or monthly in that language, and our code only knew the English words.
- **To-do lists had the word NEW in them**, in Bengali, Marathi, Kannada and Telugu. Now it writes a + instead.
- The box for typing stayed tall after a long line, and "Words" was forgotten each time the app was closed.

Privacy check (27 Dec). All of it is fixed on this branch, but **the live site still saves history on its server**:

- The history and the key were in the project folder, and OneDrive copies that. **Teammates:** move `history*.json` and
  `.env` from the project to the `Unstuck` folder in your user folder. The app looks there first.
- We said that Sarvam deletes files after 8 days. It is 45 now, so photos and Word files don't go there any more.

Security check (27 Dec). Fixed on this branch:

- **The web version on your computer was open to everyone in the same Wi-Fi.** They could use up the credits, and by
  pretending to be you, read the history.
- **The Gmail connection didn't check who answers**, so someone in between could have stolen the app password.
- The key and the history were plain text. The Android app could be read with a USB cable.

Found while building Subscriptions (27 Dec). Fixed on this branch:

- **The desktop app froze for 3 seconds on the first page you opened.** The page moved the star, and a browser loads a
  frame again when it moves. Now it takes 0.04 seconds.
- **Saving could fail** when a virus scanner was looking at the file at that moment. It now tries again.
- **On a slow phone, a tap on a button could select its words** instead of pressing it (28 Dec). They can't be selected now, and
  on weak phones the star rests between pictures: a tap waited 135 ms in our test, and now about 35.

Not solved: Pillow 12, which opens photos, has known holes. Pillow 13 fixes them, but needs Python 3.11, and Streamlit
doesn't allow it yet. So we open only real JPEG and PNG files, and the browser draws most photos again first. And if you
lose your Windows account or reset its password from outside, the locked files can't be opened any more.

Known, and not fixed: a plan sometimes has a step too many, and what we make is sometimes a bit plain.

Found while using the app:

- **"I didn't start" sent you back to the first page** (26 Dec, found while testing real
  mode). Fixed: the coach now gets firmer and gives a smaller step.
- **The steps were too basic, and saying so counted as an excuse** (26 Dec). Fixed: the coach
  asks how far you have got, plans at that level, and makes the plan harder if you say so.
- **The coach treated struggling as an excuse** (26 Dec). Fixed: it helps solve the problem
  first, then goes back to the same step. Struggles are never counted or teased.
- **The coach kept talking about a lab report** (26 Dec). Not a bug: the app was still in
  practice mode. It reads `.env` only when it starts, so restart it after changing `.env`.

## Decisions

- The app is called **Unstuck**, but the repo stays `just-start`, because that link has
  already been submitted. Do not rename it before judging ends.
- The coach may tease and be strict, but never insults or shames.
- The rocket art is original. It was inspired by krillion.io, with nothing copied.
- The edge of the universe is meant to be very hard to reach: over 20 tasks in one day.

## Ideas for later: more Sarvam products

Dictate, photos and the user's own voice are done. The others are not started.

- Already used: Sarvam 105B and Prism (both through Token Factory), Saaras, Bulbul, Mayura,
  Document AI, Dictate, Gemma 4 (Token Factory) and voice cloning (Content Studio).
- **Content Studio** can also dub the demo video into Hindi or Tamil. No code. Dubbing costs 40 rupees a minute
  for each language, so about 120 for the 3-minute demo.
- **Voice Agents**, a "Talk it through" button: a live conversation. Big job, about 3.50
  rupees a minute, and it would not know the user's excuses or fuel without extra work.
- **Cowork**, a "Find me an example" button: an agent made in Cowork that the app calls through
  Sarvam's Managed Agents. Not checked yet: the price, and whether it can search the web for us.

## Next steps

1. Everyone tests with real replies and reports problems. Handwriting and the
   microphone matter most, because nobody has tried them in this version.
2. Fix the important problems first.
3. Test the live site by voice, on a laptop and a phone. Try everyday help on a real phone with real
   papers: a bill, a chat and your fridge.
4. Prepare the demo, and check Discord for the final submission details.
5. Commit something every day: the leaderboard counts daily commits.

Deadline: 12 AM IST on 30 December, so 29 December is the last full day.
