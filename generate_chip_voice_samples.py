# generate_chip_voice_samples.py -- mlajsi_axonris voice_book entry
# (studio_knowledge/voice_book.json), voice_source "Chip", pitch_speed_locked.
#
# "Chip" is Yugi's own placeholder label (KNJIGA-GLASOV.md, 2027-01-01) --
# not a name tied to any specific TTS platform (checked against the live
# Higgsfield voice catalog in an earlier round: not a preset there either).
# This generates real candidate audio with Kokoro-82M (Apache-2.0 weights,
# MIT code, CPU-only, already installed locally at
# tools/video_factory/kokoro-v1.0.onnx + voices-v1.0.bin -- no new install,
# no GPU/ROCm risk) so Yugi and Muse can actually HEAR candidates instead
# of discussing the idea of a voice in the abstract.
#
# Sample line is deliberately NOT story dialogue (no script line for this
# character exists yet in projekt/lik/LIK.md) -- a neutral sentence, same
# convention as tools/video_factory/make_voice_samples.py's own sample
# text, purely to compare voice tone/warmth.
#
# speed=1.0, no pitch shift anywhere below -- respects this voice's own
# pitch_speed_locked=true rule (voice_book.check_no_pitch_speed_override).
import os

import soundfile as sf
from kokoro_onnx import Kokoro

MODEL = r"C:\Users\Blaz\Desktop\agentstudio\tools\video_factory\kokoro-v1.0.onnx"
VOICES = r"C:\Users\Blaz\Desktop\agentstudio\tools\video_factory\voices-v1.0.bin"
SAMPLE_TEXT = "I'm not giving up. Not now, not after everything."
OUT_DIR = "voice_samples"

# Three warm/younger-reading American male presets from the real Kokoro
# voice pack (no blending, no pitch/speed edit -- just the base presets,
# so Muse hears what Kokoro actually sounds like, not a Claude-tuned mix).
CANDIDATES = ["am_puck", "am_liam", "am_echo"]

kokoro = Kokoro(MODEL, VOICES)
available = kokoro.get_voices()
missing = [v for v in CANDIDATES if v not in available]
if missing:
    raise SystemExit(f"Expected voices not found: {missing}. Available: {available}")

os.makedirs(OUT_DIR, exist_ok=True)
for voice in CANDIDATES:
    samples, sample_rate = kokoro.create(SAMPLE_TEXT, voice=voice, speed=1.0, lang="en-us")
    out_path = os.path.join(OUT_DIR, f"chip_candidate_{voice}.wav")
    sf.write(out_path, samples, sample_rate)
    print(f"Wrote {out_path}")

print("Done. 3 Chip voice candidates ready for Yugi/Muse to compare.")
