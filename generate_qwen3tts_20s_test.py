# generate_qwen3tts_20s_test.py -- Blaz asked for a ~20s real test clip to
# actually listen to, after the first Kokoro candidates sounded bad. Qwen3-TTS
# (QwenLM/Qwen3-TTS, Apache-2.0) confirmed working CPU-only (no CUDA/ROCm, no
# AMD GPU risk) in test_qwen3tts_feasibility.py -- this generates one longer
# sample per candidate speaker so he can compare.
#
# Text is a neutral test sentence, not story dialogue (none exists yet for
# this character in projekt/lik/LIK.md).
import time

import soundfile as sf
import torch
from qwen_tts import Qwen3TTSModel

TEXT = (
    "I'm not giving up. Not now, not after everything. I've made it this far and "
    "I'm not about to stop just because it got hard. Whatever happens next, whatever "
    "this place really is, I'm still here, and I'm going to find my way back."
)

model = Qwen3TTSModel.from_pretrained(
    "Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice", device_map="cpu", dtype=torch.float32,
)

# Two candidates: Aiden (sunny American male) plain, and the same voice with
# a "warm, tired young boy" instruct -- so Yugi/Muse hear the base timbre AND
# what instruction-based emotion control actually changes.
candidates = {
    "chip_candidate_qwen3tts_aiden_plain": {"speaker": "aiden", "instruct": ""},
    "chip_candidate_qwen3tts_aiden_warm_tired": {
        "speaker": "aiden",
        "instruct": "Warm, determined young voice, slightly tired but refusing to quit.",
    },
}

for name, params in candidates.items():
    t0 = time.time()
    wavs, sr = model.generate_custom_voice(text=TEXT, language="English", **params)
    out_path = f"voice_samples/{name}.wav"
    sf.write(out_path, wavs[0], sr)
    duration_sec = len(wavs[0]) / sr
    print(f"{out_path}: {duration_sec:.1f}s audio, generated in {time.time() - t0:.1f}s")

print("Done.")
