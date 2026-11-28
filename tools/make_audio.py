"""Record every sentence Pip can say with natural voices (Kokoro, open source, runs offline).

Usage: python make_audio.py speech.json SITE_DIR/audio [--check]
Needs: pip install kokoro-onnx soundfile (and faster-whisper for --check), ffmpeg, and
kokoro-v1.0.onnx + voices-v1.0.bin (github.com/thewh1teagle/kokoro-onnx releases) in the current folder.

French: whole French sentences, and any «French» span inside an English sentence, are spoken
by the French voice. Run check_french.py after adding French: it listens to every French word
and phrase and records which recording passes in fr_choices.json.
Only new sentences are recorded. Writes manifest.json listing every clip.
"""
import json, os, re, subprocess, sys, tempfile
import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro

EN = ("af_heart", "en-us", 0.92)
FR = ("ff_siwis", "fr-fr", 0.88)

# (regex on espeak French phonemes, replacement). Each fixes a known espeak mistake.
FR_FIX = [
    (r"\bil i a\b", "il ja"),              # "il y a" is /ilja/, not "il i a"
    (r"nˈɔ̃bʁz", "nˈɔ̃bʁ"),                  # "nombres": final s is silent
    (r"fˈin\b", "fˈin"),                   # "Finn" said the French way, /fin/ (kept as is)
]
# Whole-text overrides when a word must be said a specific way (letter names, isolated words).
FR_WORD = {
    "mer": "mˈɛʁ",
}

k = None
def kokoro():
    global k
    if k is None:
        k = Kokoro("kokoro-v1.0.onnx", "voices-v1.0.bin")
    return k

def fr_phonemes(text):
    t = text.strip()
    if t.lower().strip(".!?, ") in FR_WORD:
        return FR_WORD[t.lower().strip(".!?, ")]
    p = kokoro().tokenizer.phonemize(t, "fr-fr")
    for a, b in FR_FIX:
        p = re.sub(a, b, p)
    return p

# French candidates, tried in this order. check_french.py listens to each one and stores the
# first that passes for every French word or phrase in fr_choices.json; make_audio uses that choice.
# (Piper "siwis" and Kokoro "ff_siwis" are trained on the same French speaker, so they sound alike.)
FR_SOURCES = ["piper-siwis", "piper-siwis-slow", "kokoro", "kokoro-excl", "piper-tom", "piper-siwis-excl"]
CHOICES_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fr_choices.json")
FR_CHOICE = json.load(open(CHOICES_FILE, encoding="utf-8")) if os.path.exists(CHOICES_FILE) else {}
PIPER_DIR = os.environ.get("PIPER_DIR", "piper")
_piper = {}

def resample(a, sr, to=24000):
    if sr == to:
        return a.astype(np.float32)
    n = int(round(len(a) * to / sr))
    return np.interp(np.linspace(0, len(a) - 1, n), np.arange(len(a)), a).astype(np.float32)

def piper(text, name, slow=False):
    from piper import PiperVoice, SynthesisConfig
    if name not in _piper:
        _piper[name] = PiperVoice.load(os.path.join(PIPER_DIR, name + ".onnx"))
    v = _piper[name]
    cfg = SynthesisConfig(length_scale=1.2 if slow else 1.05)
    a = np.concatenate([ch.audio_float_array for ch in v.synthesize(text, syn_config=cfg)])
    return resample(a, v.config.sample_rate), 24000

def fr_say(text, source):
    t = text.strip()
    single = len(t.strip(".!?, ")) <= 1
    if single:
        t = t.strip(".!?, ")
    if source.startswith("kokoro"):
        ph = fr_phonemes(t).rstrip(".!") + ("!" if source.endswith("excl") else ".")
        return kokoro().create(ph, voice=FR[0], speed=FR[2], is_phonemes=True)
    end = "!" if source.endswith("excl") else ("." if single or not t[-1] in ".!?" else "")
    tt = fix_fr_text(t) + end
    if source.startswith("piper-tom"):
        return piper(tt, "fr_FR-tom-medium")
    return piper(tt, "fr_FR-siwis-medium", slow="slow" in source)

def fix_fr_text(t):
    # espeak (used by Piper) gets these wrong on its own; give the right sounds directly
    t = re.sub(r"\b[Ii]l y a\b", "[[ ilja ]]", t)          # il y a = /ilja/
    t = re.sub(r"\bnombres\b", "[[ nˈɔ̃bʁ ]]", t)           # the final s is silent
    return t

TAKES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fr_takes")
def take_path(t):
    import hashlib
    return os.path.join(TAKES_DIR, hashlib.sha1(t.encode("utf-8")).hexdigest()[:16] + ".wav")
def save_take(t, a, sr):
    os.makedirs(TAKES_DIR, exist_ok=True); sf.write(take_path(t), a, sr)

def say(text, lang):
    t = text.strip()
    if not t:
        return np.zeros(0, dtype=np.float32), 24000
    if lang == "fr":
        if os.path.exists(take_path(t)):       # the exact recording check_french.py verified
            a, sr = sf.read(take_path(t), dtype="float32"); return a, sr
        print("WARNING: French not yet checked, run check_french.py:", t)
        return fr_say(t, FR_CHOICE.get(t, FR_SOURCES[0]))
    voice, code, speed = EN
    if len(t.strip(".!?, ")) <= 1:   # single letters: say the letter on its own
        t = t.strip(".!?, ") + "."
    return kokoro().create(t, voice=voice, speed=speed, lang=code)

def segments(sentence, lang):
    """«...» spans are French; everything else is the sentence's own language."""
    out = []
    for part in re.split(r"(«[^»]*»)", sentence):
        if not part.strip():
            continue
        if part.startswith("«"):
            out.append((part[1:-1].strip(), "fr"))
        else:
            out.append((part.strip() if lang == "fr" else part, lang))
    return out

def record(sentence, lang, mp3):
    pieces, sr = [], 24000
    for text, l in segments(sentence, lang):
        if not re.search(r"\w", text):     # bare punctuation between spans: a short pause
            pieces.append(np.zeros(int(sr * 0.08), dtype=np.float32)); continue
        a, sr = say(text, l)
        pieces += [a, np.zeros(int(sr * 0.06), dtype=np.float32)]
    audio = np.concatenate(pieces)
    with tempfile.NamedTemporaryFile(suffix=".wav") as w:
        sf.write(w.name, audio, sr)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", w.name,
                        "-af", "silenceremove=start_periods=1:start_threshold=-50dB,areverse,silenceremove=start_periods=1:start_threshold=-50dB,areverse,apad=pad_dur=0.05",
                        "-ac", "1", "-c:a", "libmp3lame", "-b:a", "48k", mp3], check=True)

def main(speech_json, out_dir, *flags):
    items = json.load(open(speech_json, encoding="utf-8"))
    os.makedirs(out_dir, exist_ok=True)
    made = 0
    for it in items:
        mp3 = os.path.join(out_dir, it["id"] + ".mp3")
        if not os.path.exists(mp3):
            record(it["s"], it["lang"], mp3); made += 1
    json.dump(sorted(it["id"] for it in items), open(os.path.join(out_dir, "manifest.json"), "w"))
    print(f"recorded {made} new, {len(items)} in manifest")

if __name__ == "__main__":
    main(*sys.argv[1:])
