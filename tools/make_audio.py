"""Record every sentence Pip can say with a natural voice (Kokoro, open source, runs offline).

Usage: python make_audio.py speech.json SITE_DIR/audio
Needs: pip install kokoro-onnx soundfile, ffmpeg, and kokoro-v1.0.onnx + voices-v1.0.bin
(from github.com/thewh1teagle/kokoro-onnx releases) in the current folder.
Only new sentences are recorded; existing clips are kept. Writes manifest.json listing every clip.
"""
import json, os, subprocess, sys, tempfile
import soundfile as sf
from kokoro_onnx import Kokoro

VOICE = {"en": ("af_heart", "en-us", 0.92), "fr": ("ff_siwis", "fr-fr", 0.9)}

def main(speech_json, out_dir):
    items = json.load(open(speech_json, encoding="utf-8"))
    os.makedirs(out_dir, exist_ok=True)
    k = Kokoro("kokoro-v1.0.onnx", "voices-v1.0.bin")
    made = 0
    for it in items:
        mp3 = os.path.join(out_dir, it["id"] + ".mp3")
        if os.path.exists(mp3):
            continue
        voice, lang, speed = VOICE[it["lang"]]
        text = it["s"]
        if len(text.strip(".!? ")) <= 1:          # single letters: say the letter clearly
            text = text.strip(".!? ") + "."
        samples, sr = k.create(text, voice=voice, speed=speed, lang=lang)
        with tempfile.NamedTemporaryFile(suffix=".wav") as w:
            sf.write(w.name, samples, sr)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", w.name,
                            "-af", "silenceremove=start_periods=1:start_threshold=-50dB,areverse,silenceremove=start_periods=1:start_threshold=-50dB,areverse",
                            "-ac", "1", "-c:a", "libmp3lame", "-b:a", "48k", mp3], check=True)
        made += 1
    keep = sorted(it["id"] for it in items)
    json.dump(keep, open(os.path.join(out_dir, "manifest.json"), "w"))
    print(f"recorded {made} new, {len(keep)} in manifest")

if __name__ == "__main__":
    main(*sys.argv[1:3])
