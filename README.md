# Finn's Practice

Standalone iPad practice app (no AI). Served by GitHub Pages from main.
Lessons live in SAMPLE_LESSONS in index.html.

## Voice
Pip's lines are pre-recorded with Kokoro (open-source, Apache-2.0), one mp3 per sentence in `audio/`.
To add lines after changing lessons: serve the site, run `node tools/collect_speech.js <url> speech.json`,
then `python tools/make_audio.py speech.json audio`. Any line without a clip falls back to the iPad voice.
