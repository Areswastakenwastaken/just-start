# Just Start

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

## Who owns what

| File | Job | Next task |
|---|---|---|
| `voice.py` | Speech in and out | Choose a voice, test mixed-language speech |
| `coach.py` | What the coach says | Tune the prompts, write `check_in()` |
| `app.py` | Page and timer | Spoken check-in when the timer ends |
| `store.py` | Saved history | Count repeated excuses |

## Sarvam products used

- Saaras v4: speech to text
- Sarvam 105B: finds the blocker and picks the first step
- Bulbul v3: speaks the reply

## Known limits

- Recordings must be under 30 seconds.
- History is one file shared by everyone using the app, and a hosted copy may
  lose it on restart. Give each user their own history before sharing it widely.
