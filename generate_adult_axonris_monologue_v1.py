# generate_adult_axonris_monologue_v1.py -- Yugi's D-request 2027-01-02:
# replace block1-3's placeholder monologue with a real studio voice.
# Canon (projekt/KNJIGA-GLASOV.md, KNJIGA-PROJEKTA.md): adult Axonris's
# inner monologue is mouth-still (post-dub), voice depresiven/miren/nizek/
# pocasen. Onsets are fixed by Yugi's instruction and must not move:
# block1 5.5s, block2 13.5s, block3 1.2s (all relative to each block's OWN
# clip start). Output is then slowed with `ffmpeg -filter:a atempo=0.8`
# (not done here -- see reports/ODGOVOR-CLAUDE-6.md for the exact
# ffmpeg/ambience/mux pipeline that turned this into the final mix).
import time

import soundfile as sf
import torch
from qwen_tts import Qwen3TTSModel

INSTRUCT = (
    "Depressed, calm, low-pitched, slow adult male voice, exhausted, "
    "speaking quietly to himself, no energy, resigned tone."
)

LINES = {
    "blok1": "No gift. Just the one who stays.",
    "blok2": "The city never sleeps. It just stops noticing you.",
    "blok3": "Mom would have left something warm.",
}

model = Qwen3TTSModel.from_pretrained(
    "Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice", device_map="cpu", dtype=torch.float32,
)

for block, text in LINES.items():
    t0 = time.time()
    wavs, sr = model.generate_custom_voice(
        text=text, language="English", speaker="eric", instruct=INSTRUCT,
    )
    out_path = f"voice_samples/adult_axonris_{block}_eric_v1.wav"
    sf.write(out_path, wavs[0], sr)
    duration_sec = len(wavs[0]) / sr
    print(f"{out_path}: {duration_sec:.3f}s audio, generated in {time.time() - t0:.1f}s")

print("Done.")
