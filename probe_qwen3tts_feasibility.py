# test_qwen3tts_feasibility.py -- one-off feasibility probe, NOT part of
# the pytest suite (run directly: python test_qwen3tts_feasibility.py).
#
# Blaz said: namesti vse kar rabis, poglej ce sploh dela na tem racunalniku
# preden kaj obljubim. AMD RX 7800 XT, no CUDA/ROCm on Windows -- this must
# run CPU-only (device_map="cpu", dtype=float32). If it fails or is too
# slow, the fallback is the already-working Kokoro path (voice_samples/).
import time

import soundfile as sf
import torch
from qwen_tts import Qwen3TTSModel

print("Loading Qwen3-TTS-12Hz-0.6B-CustomVoice (smallest model) on CPU...")
t0 = time.time()
model = Qwen3TTSModel.from_pretrained(
    "Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice",
    device_map="cpu",
    dtype=torch.float32,
)
print(f"Loaded in {time.time() - t0:.1f}s")
print("Supported speakers:", model.get_supported_speakers())

text = (
    "I'm not giving up. Not now, not after everything. "
    "I've made it this far and I'm not about to stop just because it got hard. "
    "Whatever happens next, I'm still here."
)

t0 = time.time()
wavs, sr = model.generate_custom_voice(
    text=text,
    language="English",
    speaker="Aiden",
    instruct="Warm, determined young voice, slightly tired but refusing to quit.",
)
gen_time = time.time() - t0
sf.write("voice_samples/chip_candidate_qwen3tts_aiden.wav", wavs[0], sr)
duration_sec = len(wavs[0]) / sr
print(f"Generated {duration_sec:.1f}s of audio in {gen_time:.1f}s (CPU)")
print("Wrote voice_samples/chip_candidate_qwen3tts_aiden.wav")
