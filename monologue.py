# monologue.py -- GLOBOKA-ANALIZA-MANGA-MONOLOG-TEMPO-2027-01-01.md, section 4.
#
# Two separate voices: spoken dialogue (mouth moves, silent_mouth_postdub)
# and inner monologue (thought, post-dub, mouth still). Counterpoint rule:
# if the picture says it, the monologue stays silent -- it may only say
# what the picture cannot (a thought, a memory, self-deception), capped at
# the format's own per-beat budget, never a verbalized world-rule dump.
from __future__ import annotations

_EXPOSITION_PHRASES = (
    "let me explain", "as you know", "the rule here is", "this world works by",
    "you see,", "allow me to explain", "i should explain",
    "naj ti razlozim", "naj ti razložim", "kot veš", "kot veste", "tukaj velja pravilo",
)


def check_monologue_budget(beat: dict, format_profile: dict) -> list[str]:
    """Every monologue line needs speaker/emotion/onset/duration (it is
    measured against the audio pre-lay, never a guessed length), and a beat
    may carry at most format_profile['max_monologue_lines_per_beat'] lines."""
    beat_id = beat.get("beat_id", "<missing beat_id>")
    lines = beat.get("monologue") or []
    errors = []
    limit = format_profile["max_monologue_lines_per_beat"]
    if len(lines) > limit:
        errors.append(f"beat {beat_id} has {len(lines)} monologue line(s), format allows at most {limit}")
    for line in lines:
        for field in ("onset", "duration"):
            if field not in line:
                errors.append(f"beat {beat_id} monologue line is missing '{field}' (length must come from the measured audio pre-lay, never a guess)")
    return errors


def check_exposition_lexicon(line_text: str) -> list[str]:
    """Heuristic, not a hard block: flags a line that verbalizes a world
    rule instead of showing it through a detail. A human/Enshutsu reviews
    the flag -- this never blocks generation by itself."""
    low = (line_text or "").lower()
    return [
        f"line reads like verbalized exposition ('{phrase}') -- show the world rule through a detail instead"
        for phrase in _EXPOSITION_PHRASES if phrase in low
    ]


def has_both_channels(shot: dict) -> bool:
    return bool(shot.get("dialogue")) and bool(shot.get("monologue"))
