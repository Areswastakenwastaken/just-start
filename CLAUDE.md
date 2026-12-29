# Unstuck: project context

A voice coach that talks people into STARTING a task they are avoiding.
Entry for the Sarvam Year-End Hackathon, Stop Procrastinating track, team of four.

## Hackathon facts

- Runs 12 AM IST Dec 25 to 12 AM IST Dec 30, 2026. Dec 29 is the last full day.
- Must use at least one Sarvam AI product. The app itself must run on Sarvam models.
- Judges' review is 90% of the score. The live leaderboard is 10% (public repo,
  daily commits, Sarvam products used, social posts).
- Final submission details are shared on the hackathon Discord.

## How the app should work

1. The user says what they are avoiding, in any language mix. (built)
2. The coach asks one natural question to find the blocker, with one or two guesses that fit
   this task. If the user already said why, it skips this question. (built)
3. It asks two follow-up questions about the task: how far the user has got, and what the
   finished thing should be. Then it makes a plan of 5 to 10 steps at their level, gives
   the first one and starts a 5-minute timer. (built)
4. When the timer ends, it asks aloud what got done. A finished step leads to the next one
   in the plan, a half-done step continues, and a skipped step gets smaller. "Too basic"
   is not an excuse: the coach makes the rest of the plan harder. (built)
   Struggling is not an excuse either. Someone who is stuck, or presses "I'm stuck", goes to
   the help stage, which has no timer. The coach suggests a fix, tries another if that
   fails, and then returns to the same step. Help is about 100 words, and up to 2,000 if they ask for detail: the main point is said
   aloud, and the rest is shown in a box that scrolls. Other replies stay short, because they are
   read aloud. With schoolwork it teaches the method and never gives the answer. It must be 80% sure before it blames anyone.
   "Say it instead of typing" pauses the timer and turns speech into a tidy draft (Dictate).
   They can edit it, copy it or have it checked. It must stay in the user's own words.
5. It remembers excuses, but never counts a real struggle as one: "third time you've said you'll do it after dinner." It
   teases from the third time on. (built)
6. Each step comes with a practical tip. (built)
7. The coach starts kind (strictness 0) and gets stricter, up to 3, when the user
   skips a step or changes the subject. Trying softens it by one, and being ill or
   very upset resets it to 0. It must never insult or shame. (built)
8. A menu sets the coach's language at any time: 11 languages, or "Same as me".
   Switching repeats the current line in the new language. It always translates what the coach said first,
   because a translation of a translation gets worse each time. (built)
9. The coach is a star that ages as things get done: 5 points for each step, 35 for finishing the whole task. It goes from
   blue to yellow, red giant, supernova and black hole (280 points, about four tasks), and starts again every day. (built)
10. The answer box takes a file. Before the timer it is reference material, such as an
   assignment sheet. At the check-in it is the user's work: the coach judges the step by
   the file, mentions the main mistake aloud and lists its notes. It gives hints
   and never does the work. File contents are not saved in the history. (built)
   Work is checked twice at the same time, once for meaning (logic, sums, facts, sentences
   that do not belong) and once for grammar and spelling, with up to five notes each.
   If the new file is mostly the same as the first one, such as a corrected CV, it is checked
   by itself. The coach must never tell anyone to claim something that is not true.
11. Everything typed or said to the coach is first checked for danger. If someone may hurt themselves,
   the task stops and the care stage shows a fixed message with Tele-MANAS (14416) and 112. Never let
   the model write that message. Plans that would hurt someone are refused. (built)
12. An answer is kept in `s.pending` until the coach has replied, and results are saved only once
   every reply has arrived. So a click or a failure in the middle loses nothing. (built)
13. A photo of anything except a page of writing is looked at by Gemma 4, which describes it for Sarvam
   105B and writes the notes. The coach's reply to a photo has no extra tip, because it made up wrong
   ones. It must never tell anyone to change a measurement to make it fit. (built)
14. "Hear the coach in your own voice": the user reads a consent sentence with a new word each time, and
   voice cloning speaks the coach's lines. The recording stays in memory only and is never saved.
   Don't weaken the consent check. The care message always uses the normal voice. (built)
15. A greeting or small talk is not a task: the app asks again. Someone who is ill or grieving before the
   plan is told to rest first. If they say the whole task is finished, it ends there with all the fuel.
   After three half-done tries at a step, the plan moves on. (built)
16. The coach never works out a sum in a step or tip, because it gets them wrong without thinking. For
   chores such as a message, a call or a meal, the help stage writes the real words or steps. (built)

17. Everyday help, made for phones: write a message, explain a paper, a to-do list, reminders and a meal.
   It only gets things ready: the person sends, saves or buys. It must never say something about a
   paper that is not in it, so Prism checks every sentence, and Python works out dates and checks
   numbers. Scams, threats and cries for help get fixed warnings from `everyday.py`, never written by
   the model. Schoolwork goes to the coach. A finished chore earns 5 points. (built)

18. The first page fixes problems instead of coaching: the user wants it to do things, not to tell them what
   to do. `fixer.py` splits a problem up, makes the first part and plans the rest. The model must
   see the whole problem at once: cut up first, it planned badly. Python makes the schedule, never the model. Missed things are moved without scolding. Never invent facts in what it
   makes, and never answer schoolwork: set up headings with questions. Steps 2 to 7 above now start with
   the "Coach me instead" button. (built)

19. "Catch me up" reads mail, calendars, chats and task apps, and finds what matters. It can only read: never add code that
   sends, changes or deletes something in someone's account. None of the connected apps may work
   online, because every visitor would see the owner's (`only_here` in `app.py`). (built)
20. The app learns lasting facts about the user, and never private ones such as health, religion, politics or
   income. They can see and delete everything. Don't weaken that check. (built)

21. The same `app.py` also runs as an Android app and a desktop app, without Streamlit. `local/streamlit.py`
   stands in for it and knows only the commands that we use, so a new `st.` command must be added there
   and in `local/page.html` too. In `fill` there, never move the star: a frame that moves loads again, which froze the app. Never put a key in these apps: people type in their own.
   On Windows it is a real program with its own window, which can be installed and uninstalled.

22. "Subscriptions" lists the payments that come back, warns two days before each one, and plans cancelling them in time.
   Python finds them in bank statements and SMS on the device: never send those to Sarvam, and never take a PDF
   there, because Sarvam keeps it for 45 days. Gmail receipts and what the user types do go to Sarvam. The app never pays or cancels
   anything itself. A price or day that nobody said must stay empty. (built)

23. "My alarm" says when to get up. Python works it out in `alarm.py` from when they fall asleep, what comes first tomorrow and
   work that is late: never less than 7 hours of sleep for extra work. When they sleep is a fact about them that stays on the
   device: never send it to Sarvam. The app doesn't set the alarm itself: the phone's clock opens, and they save it. (built)

24. "My goals" are the facts that start with "You want". Each goal gets a path of small steps once, and the app suggests the next
   one. It only goes into their day when they ask. Good news in "Catch me up" has its own check in `inbox.py`, because a friend's
   "I got the job!" is not theirs, and the model mixes that up. (built)

25. "Explain this" also explains any topic. `SIZES` in `everyday.py` decides how long the answer gets: 2,000 words is the most, never the
   goal. "Download PDF" makes a real file (`pdf.py`,
   only Western letters). For Hindi and the others, "Save as PDF" (`phone.py`) puts a white page in `#paper` and prints it. Under each PDF
   it says that AI can be wrong. Explaining a school topic is fine, but the questions of an assignment go to the coach. (built)

26. Prism puts the steps of a plan in order (`in_order` in `fixer.py`), because the model may return a book before it is in the bag. (built)

27. Everything typed is checked for scams (`is_trick` in `everyday.py`), or "enter the OTP" becomes a step in their plan. A victim gets the
   fixed warning, and is never refused as if they were the scammer. `TRICK` lists what a scam needs, such as a link or a number to call: a
   strict bill without one is not a scam. (built)

28. On "My day", only a clear wish changes the plan. If `what_now` in `fixer.py` is unsure, it is small talk. Practice mode saves in its own files
   (`file_for` in `store.py`): never put a ready-made example into the real ones, also not when the daily limit is reached. (built)

29. "Check my email" is a request to the app, and not a task to plan. `which_page` in `everyday.py` knows what they ask for, and `do_as_asked` in
   `app.py` does it on every page. What the app can't do, such as opening Chrome, it says honestly. When you test, never load the owner's mail or
   other keys: only `SARVAM_API_KEY`. (built)

30. Nobody has to look for the right page: `belongs_elsewhere` in `everyday.py` sees if they ask for something that the open page is not
   for, and then it is done like on the first page. So the sidebar shows only four pages, and the others fold away under More. (built)

31. Anything that sounds like a yes sets a reminder (`is_it_right` in `everyday.py`), but "yes, but at 8" is a change. It goes into My day with
   `often` and `first`, and comes back if it repeats. The Android app rings by itself. The Windows app rings only while it is open (`ring` in
   `local/desktop.py`), with its own small window that stays, because people missed Windows' notifications, and the website can't, so always say honestly who will remind them. (built)

32. Quality comes before credits. What the app makes, and every new message, is written three times at once, and the best one is kept
   (`best_of` in `coach.py`). Thinking longer took 20 to 50 seconds and hardly helped, so don't use it where someone waits. (built)

33. "Write a toast" or "I need a caption" gets the text itself, and no plan (`wants_text` in `everyday.py`, `one_text` in `fixer.py`). (built)

34. "Make it 8", "an hour later" and "delete the water reminder" work for everything on My day, from every page (`change_planned` in `app.py`,
   `edit_wish` in `everyday.py`). `last_reminder` is the one that they have just set, so they needn't name it. Python settles the hour
   (`right_hour`, `shifted`): for something at 11 PM, 8 is 8 in the evening. "Undo" brings back what was deleted. "Not tonight" never deletes. (built)

36. Long answers are laid out like good notes: headings with #, short paragraphs, lists with - or 1., and **bold** key words. `show_line` in
   `app.py` and `pdf.py` draw these. The main point stays plain, because it is read aloud. (built)

35. "Take my pills at 9 pm" is a reminder too, without the word remind (`is_reminder` in `everyday.py`). (built)

Steps 4 and 5 are what make this more than a chatbot. Do them before any extras.

## Files

- `voice.py`: speech in and out
- `coach.py`: prompts and coach replies
- `reader.py`: turns an uploaded file into text. Text files are free to open; Sarvam
  reads PDFs, Word files are opened here, and photos go to `eyes.py`
- `eyes.py`: looks at photos with Gemma 4, an open model from Token Factory
- `fixer.py`: splits a problem up, makes the first part and fits the rest into the user's days
- `local/`: the small server and page for the phone and desktop apps. `desktop.py` opens the window (it needs
  `pip install pywebview`), `desktop.spec` makes `Unstuck.exe` and `install.ps1` installs it
- `android/`: the Android app. `.github/workflows/apps.yml` builds it and the Windows program on GitHub
- `connect.py`: reads Gmail, Google Calendar, shared Google Docs, exported chats and GitHub. What comes from GitHub is
  never sent to Sarvam, and only fine-grained tokens are accepted, because older ones can change things. Any private
  calendar link works, and what is due in it (Moodle, Canvas, Todoist) counts as a task
- `apps.py`: the other apps: GitLab, Trello, Notion, Linear, Slack and other mail. A new one needs a line in `TASKS` or `MESSAGES`
  there, its key in `safe.SECRETS`, and a card in `local/setup.html`. Only take an app whose key can be limited to reading,
  and check that if the app can tell. What comes from task apps and calendars is never sent to Sarvam
- `inbox.py`: finds what matters in them, sees clashes and asks for another time
- `about_you.py`: what the app learns about the user
- `alarm.py`: works out when to get up. `goals.py`: the next small step for each goal
- `subs.py`: finds payments that come back, adds them up and works out the next day
- `everyday.py`: what the everyday helpers say, and the checks that keep them honest
- `pdf.py`: makes the PDF file of a long explanation
- `phone.py`: the camera button, the WhatsApp, Share and Copy buttons, and a copy of the to-do list in
  the browser. They are in JavaScript because Streamlit doesn't have them
- `app.py`: Streamlit page, timer and stages (task -> blocker -> details
  -> timer -> check_in, which loops back to timer. Someone stuck goes to help first, and
  draft is for saying the work out loud. everyday is for chores. care is for someone in danger, and voice is for recording your own voice)
- `store.py`: what we save. On your own computer or phone it goes into JSON files in the `Unstuck` folder of your user
  folder, never in the project, because OneDrive may copy that to the internet. Online it stays in the visitor's
  browser, and the server never writes it to a file. Keep it that way
- `safe.py`: locks the keys and everything we save, with the Windows account of the user. Keys that someone writes into
  the `.env` of the `Unstuck` folder are moved into the locked `keys.json` by itself. To look into a locked file:
  `python safe.py history.json`. Always save with `store.write`, never with `write_text`
- `budget.py`: counts what Sarvam costs each day in `spending.json` in that folder. There is no limit, unless `DAILY_LIMIT` is set: after that
  many rupees everyone gets practice mode until midnight. Every new paid call must add its cost here
- `rocket.py`: the stages of the star's life. The name is from an older version
- `style.css`: makes the sky fill the window. The coach's words float in the middle, with a slim box for typing and
  a few small buttons below. Every page is opened from the sidebar (`side_menu` in `app.py`), which folds into icons,
  or slides away on a small window. A new page or menu item belongs there, not on the first page.
  Keep the page minimal. Colours and font are in `.streamlit/config.toml`
- `trip.html`: draws the star and the sky with WebGL (JavaScript, shown by `rocket.py`). It reads the points and the
  panel's position from the page, so it never reloads

Each teammate mostly owns one file. Keep changes inside the file being worked on
and say so if another file has to change.

## Sarvam SDK notes (checked against sarvamai 0.1.52)

- Speech to text: `saaras:v4`, clips under 30 seconds. It hears a word in complete silence, so
  `voice.recording_problem` checks each recording first.
- Chat: `client.chat.completions_v2`, model `sarvam-105b`. Thinking is on unless
  `reasoning_effort="none"` (`None` does not turn it off). Without it a reply takes about
  half a second instead of 5 to 10. Plans and checking work use "low". Solving a problem
  uses "high", because "low" sometimes gave wrong sums. Thinking tokens count towards `max_tokens`, so a low limit can return empty content.
- Dictate: `client.dictate.transcribe`, clips up to 30 seconds. `text` is the tidy version and
  `transcript` is what it heard. `mode="codemix"` keeps English words in English letters.
- Text to speech: `bulbul:v3`. The parameter is `language_code`, NOT
  `target_language_code`. Max 2,500 characters, 11 languages.
- A quick 105B answer (no thinking) copies names, amounts and phrases from the examples in the prompt. So
  describe what you want, and don't put example facts in. It is good at filling in numbered lines.
- With a language set, it also translates words that our code has to read, such as monthly, Friday or NEW.
  Use signs or numbers for those, and `everyday.english_day` for days. Test helpers with the language set.
- Bulbul sometimes cuts off the start of the first word, and gives almost no quiet before it. `with_quiet` in `voice.py` adds a quarter of a
  second, and asks again if the sound begins in the middle of a word. It reads ₹2.5L as "rupees L" and Rs. 1846.50 as "point five rupees".
- Prism: `client.decisions.create`, model `sarvam-prism`. One request can hold several questions. A `choice` question matches
  a new excuse to past ones. It counts as a repeat only at 80% probability or more.
  Prism also judges the check-in answer, tells struggling from excuses and spots changes
  of subject.
- Too many requests give error 429: about 60 chat replies a minute, 120 for Prism, 50 for Gemma. Wrap
  every call in `voice.patiently`, which waits and tries again.
- Photos: `client.chat.completions_v2`, model `gemma4`, with the picture as base64 in an `image_url`
  part. Sarvam 105B can't see pictures. About a second and a few paise each.
- Own voice: `client.voice_cloning.convert` with `ref_audio` (5 to 15 seconds), at most 1,000
  characters. Sending `ref_audio` each time saves nothing in the Sarvam account.
- Translating costs about 2 rupees for 1,000 letters. So `everyday.translate_long` lets Sarvam 105B do long texts.
- Translate: `client.text.translate`, model `mayura:v1`, max 1,000 characters. Here
  the parameter IS `target_language_code`. It stops at the first new line, so send one line at a time.
- Document AI: `client.doc_ai.parse` starts a job, then poll `get_status` and fetch
  `get_results`. Reads print and handwriting, at most 20 pages, about 0.50 rupees a page.
  Sarvam keeps the files for 45 days, and there is no way to delete them. So it only gets PDFs: Gemma 4 copies the
  writing in photos, and `reader.py` opens Word files itself.
- What is sent to the models is kept without a limit, until the owner of the account chooses No retention under
  Settings, Workspace, Data policy. Sarvam may also train on it unless you opt out in the account settings.
- Docs: https://docs.sarvam.ai/llms.txt

## Status

- Full flow tested with typed input and canned replies (`MOCK=1`).
- Tested with real Sarvam replies and speech. The microphone works.
- File reading and mistake checking tested with real Sarvam on one PDF and one photo-style
  page. A Word CV works too. Real handwriting is not tested yet.
- Follow-up questions, plans and "too basic" tested with real Sarvam in English and Hinglish.
- Excuse matching tested with real Prism on 12 English, Hindi and Hinglish examples.

## Working rules

- Security: don't weaken the checks in `safe.py`, `store.on_own_computer`, `Handler.allowed` and `Handler.safety` (only our
  own scripts run, and the page can't send anything elsewhere). Text from people or the model goes through `escape()`
  before it becomes HTML. Start the web version with `--server.address localhost`, or others in the Wi-Fi can reach it.
- Never open, print or commit `.env`. The repo is public. It may be in the project or, safer, in the `Unstuck` folder.
- Test with `MOCK=1` and `TIMER_SECONDS=10` first to save credits.
- Make one small change at a time, and explain it in simple terms. The team knows
  basic Python and must be able to explain the code to judges.
- After every change to the app, add a row to the version history in `STATE.md`, so the
  team can go back if something breaks. `STATE.md` also explains how to go back.
- Out of scope: logins, writing to calendars or accounts, an iPhone app.
