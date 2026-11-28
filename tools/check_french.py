"""Listen back to every French word and phrase with speech recognition (Whisper) and keep,
for each one, the first recording that comes back as the same French words.
Whisper hears each clip after a carrier phrase ("Le mot est ..."), which makes single words
far more reliable to recognise. Each passing recording is saved in fr_takes/ and make_audio.py uses exactly that recording.
Usage: python check_french.py speech.json
"""
import json, re, subprocess, sys, tempfile, unicodedata
import numpy as np
import soundfile as sf
sys.path.insert(0, __file__.rsplit("/", 1)[0])
import make_audio as m
from faster_whisper import WhisperModel

NUM = {"1": "un", "2": "deux", "3": "trois", "6": "six", "11": "onze", "12": "douze", "13": "treize", "20": "vingt"}
# words that sound exactly alike in French, so either spelling means the clip is right
SAME = [{"vingt", "vin", "vins", "vint"}, {"chats", "chat"}, {"pain", "pin", "peint"}, {"main", "maint"},
        {"mer", "mère", "maire"}, {"pas", "pa", "pât"}, {"finn", "fine", "fin"}, {"dimanche", "dimenche"}]
LETTER = {"p": {"p", "pé", "pe"}, "a": {"a", "à", "ah"}, "i": {"i", "y", "hi"}, "n": {"n", "haine", "aine", "enne"},
          "m": {"m", "aime", "emme", "hem"}, "o": {"o", "oh", "eau", "au", "haut", "ô"}}

def norm(t):
    t = unicodedata.normalize("NFC", t.lower()).replace("œ", "oe").replace("’", "'")
    t = re.sub(r"\b\d+\b", lambda mm: NUM.get(mm.group(), mm.group()), t)
    t = re.sub(r"[-«»]", " ", t)
    words = re.sub(r"[^\w' ]+", " ", t).split()
    out = []
    for w in words:
        for group in SAME:
            if w in group:
                w = sorted(group)[0]
        out.append(w)
    return out

def passes(text, heard):
    want = norm(text)
    got = norm(heard)
    for lead in (["le", "mot", "est"], ["le", "mot", "c'est"]):
        if got[:3] == lead:
            got = got[3:]
    if len(want) == 1 and want[0] in LETTER:
        return got[-1:] and got[-1] in LETTER[want[0]]
    if all(w in LETTER for w in want):
        return len(got) == len(want) and all(g in LETTER[w] for g, w in zip(got, want))
    # the carrier words are sometimes misheard ("le moët"); judge only the words after them
    return got == want or got[-len(want):] == want

def to16(a, sr):
    with tempfile.NamedTemporaryFile(suffix=".wav") as w:
        sf.write(w.name, a, sr)
        pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", w.name, "-ar", "16000", "-ac", "1", "-f", "f32le", "-"],
                             capture_output=True, check=True).stdout
    return np.frombuffer(pcm, np.float32)

def main(speech_json):
    model = WhisperModel("medium", device="cpu", compute_type="int8")
    carrier = to16(*m.fr_say("Le mot est", "piper-siwis"))
    items = json.load(open(speech_json, encoding="utf-8"))
    texts = []
    for x in items:
        for t, l in m.segments(x["s"], x["lang"]):
            t = t.strip()
            if l == "fr" and re.search(r"\w", t) and t not in texts:
                texts.append(t)
    choices, failed = dict(m.FR_CHOICE), []
    import os
    for t in texts:
        if os.path.exists(m.take_path(t)) and "--redo" not in sys.argv:
            continue                            # already verified
        tried = []
        # Piper varies a little from run to run, so each voice gets three tries
        for src in [s for s in m.FR_SOURCES for _ in range(3)]:
            a, sr = m.fr_say(t, src)
            x = np.concatenate([np.zeros(8000, np.float32), carrier, np.zeros(2400, np.float32), to16(a, sr), np.zeros(8000, np.float32)])
            segs, _ = model.transcribe(x, language="fr", beam_size=5)
            heard = " ".join(s.text for s in segs).strip()
            tried.append(f"{src}: {heard}")
            if passes(t, heard):
                choices[t] = src
                m.save_take(t, a, sr)          # ship exactly the recording that passed
                print(f"OK   {t!r:38} {src:18} heard {heard!r}", flush=True)
                break
        else:
            failed.append(t)
            print(f"FAIL {t!r:38} " + " | ".join(tried), flush=True)
    json.dump(choices, open(m.CHOICES_FILE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"\n{len(texts)} French words and phrases checked, {len(texts) - len(failed)} pass, {len(failed)} fail: {failed}")

if __name__ == "__main__":
    main(sys.argv[1])
