# LekhaVoice — Your Business. Your Language. Your Voice.

Mobile-first voice accounting for small shopkeepers. Speak in Telugu, English, Hindi, Tamil, Kannada,
Malayalam, Marathi, Bengali, Gujarati, Punjabi (Tanglish/Hinglish mixing works). Odia and Urdu can be
dictated; their replies currently fall back to English.

## Run
    pip install -r requirements.txt && python backend/app.py      # http://localhost:5000
    # or:  docker compose up --build

Voice needs Chrome/Edge/Safari and **HTTPS or localhost** (browsers block the mic on plain http over LAN).
Deploy behind HTTPS, or use a tunnel, to test on phones. A text box is always available as fallback.

## How it works
- Browser Web Speech API: speech-to-text (in the chosen language) and text-to-speech.
- `backend/voice_utils.py`: multilingual keyword/number parser + reply templates per language.
- Nothing is saved until you confirm (say "yes"/"అవును"/"हाँ" or tap Save). Entries are editable; unclear
  speech, missing amount, type or customer name triggers a specific question.
- Every answer ("How much did I earn today?", "Who owes me money?") is computed from SQLite records.
- Memory: follow-ups like "what about yesterday?" or "how much does he owe?" reuse the previous topic/customer.
- Demo data seeds automatically on first run (`database/schema.sql`, `backend/database.py`).

## Login
Demo shop: mobile **9999900000**, PIN **1234** (button on the login page). New shopkeepers can create an account;
each shop gets its own private SQLite ledger (`data/shop_<id>.db`). Set `SECRET_KEY` in production.
