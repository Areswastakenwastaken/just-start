# Unstuck

A voice coach that talks you into starting the task you're avoiding.
Built for the Sarvam Year-End Hackathon, Stop Procrastinating track.

## Run it

    python3 -m venv .venv
    source .venv/bin/activate        # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    cp .env.example .env             # then paste your own API key into .env
    streamlit run app.py

Set `MOCK=1` in `.env` to work on the page without using credits.
Restart the app after you change `.env`.

Testing it for the team? Follow `TESTING.md`.

## Who owns what

| File | Job | Next task |
|---|---|---|
| `voice.py` | Speech in and out | Choose a voice, test mixed-language speech |
| `coach.py` | What the coach says | Tune the prompts |
| `reader.py` | Reads uploaded files | Test handwriting and Word files |
| `app.py` | Page, timer and check-in | Polish the page |
| `store.py` | Saved history, excuse counts and points | Keep history when the online app restarts |
| `rocket.py` | Rocket trip powered by today's points | Add more facts |
| `trip.html` | Draws the trip as pixel art | Add sound effects |
| `style.css` | Full-window layout and the coach's panel | Polish the look |

## Sarvam products used

- Saaras v4: speech to text
- Sarvam 105B: asks about the task, makes a 5 to 10 step plan and runs the check-in
- Sarvam Prism: spots repeated excuses, judges whether you did the step and notices
  when you change the subject, which makes the coach stricter
- Bulbul v3: speaks the reply
- Document AI (Sarvam Vision): reads uploaded PDFs, Word files and photos
- Mayura: repeats the current line when you switch the coach's language

## Known limits

- Points rely on people being honest about what they did.
- Distances on the rocket trip are rough averages.
- Recordings must be under 30 seconds.
- Files can be up to 10 MB and 20 pages, and only about the first 8 pages of text are used.
  The coach reads writing, not drawings or graphs, and it can miss mistakes.
- Sarvam keeps uploaded PDFs, Word files and photos for 8 days, so don't upload private ones.
- Each online visitor has their own history, but a hosted copy may lose it on restart.
