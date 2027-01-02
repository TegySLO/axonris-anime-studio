# generate_block1to3_voice_draft.py -- AUDIO-PRIMER-ZA-CLAUDE-2027-01-02.md:
# real placeholder speech for blocks 1-3, measured (not guessed), for the
# "pre-lay" timing workflow already documented in
# studio_knowledge/06_seiyuu_foley_audio.md (voice recorded/generated
# FIRST, shot duration fits the voice afterward -- never the other way).
#
# Voice: adult Axonris is canon "Yugi post-dub" (KNJIGA-GLASOV.md) -- the
# REAL production voice is Yugi's own recording, not TTS. This generates a
# TTS placeholder only, clearly labeled, so Yugi/Muse can judge timing and
# delivery before Yugi records the real line. Qwen3-TTS, CPU-only,
# confirmed working (probe_qwen3tts_feasibility.py).
#
# Monologue lines are the exact material given in AUDIO-PRIMER-ZA-CLAUDE-
# 2027-01-02.md -- not invented here.
import time

import soundfile as sf
import torch
from qwen_tts import Qwen3TTSModel

import audio_video_mux

LINES = {
    "blok1": "No gift. Just the one who stays.",
    "blok2": "The city never sleeps. It just stops noticing you.",
    "blok3": "Mom would have left something warm.",
}

model = Qwen3TTSModel.from_pretrained(
    "Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice", device_map="cpu", dtype=torch.float32,
)

# Depressed, calm delivery -- matches ODGOVOR-MUSE-CLAUDE-2027-01-02.md's
# "odrasli depresiven miren". "ryan" (Dynamic male, strong rhythmic drive)
# swapped for a flatter instruct rather than a naturally upbeat preset.
INSTRUCT = "Exhausted, flat, quietly depressed adult male voice. No energy left. Speaks slowly, almost resigned."

report_lines = []
for block_id, text in LINES.items():
    t0 = time.time()
    wavs, sr = model.generate_custom_voice(text=text, language="English", speaker="aiden", instruct=INSTRUCT)
    gen_time = time.time() - t0
    out_path = f"voice_samples/{block_id}_adult_placeholder.wav"
    sf.write(out_path, wavs[0], sr)

    duration_sec = len(wavs[0]) / sr
    lufs = audio_video_mux.measure_lufs(out_path)
    onsets = audio_video_mux.detect_onsets_sec(out_path)
    line = f"{block_id}: {duration_sec:.2f}s, generated in {gen_time:.1f}s (CPU), LUFS={lufs}, onsets={onsets}"
    print(line)
    report_lines.append(line)

with open("voice_samples/block1to3_measurements.txt", "w", encoding="utf-8") as fh:
    fh.write("\n".join(report_lines) + "\n")
print("Done.")
