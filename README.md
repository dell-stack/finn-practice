# Finn's Practice

Standalone iPad practice app (no AI). Served by GitHub Pages from main.
Lessons live in SAMPLE_LESSONS in index.html.

## Voice
Pip's lines are pre-recorded, one mp3 per sentence in `audio/`. English: Kokoro (af_heart).
French: Piper / Kokoro voices trained on the same French speaker. French words inside English
lines are written «like this» in the lessons so they are spoken (and shown) in French.
Every French word and phrase is checked by speech recognition (`tools/check_french.py`), and the
exact recording that passed is kept in `tools/fr_takes/` and used for the site.

To add lines after changing lessons: serve the site, run `node tools/collect_speech.js <url> speech.json`,
then `python tools/check_french.py speech.json` and `python tools/make_audio.py speech.json audio`.
Any line without a clip falls back to the iPad voice.
