# format_profile.py -- GLOBOKA-ANALIZA-MANGA-MONOLOG-TEMPO-2027-01-01.md, section 3+8.
#
# Tempo, shot counts and structural requirements are a function of the
# chosen output format (short / 5min / 20min), not fixed constants. Every
# validator that checks "is this paced right" must read its limits from
# here instead of hardcoding them, so the same pipeline can serve a
# different persona's short-form clip without copy-pasting a second set
# of rules.
from __future__ import annotations

FORMAT_PROFILES: dict[str, dict] = {
    "short": {
        "name": "Short (9:16, 30-60 s)",
        "shot_count_range": (8, 15),
        "establishing_required": False,
        "hook_seconds": 2,
        "slow_start_seconds": None,
        "max_monologue_lines_per_beat": 0,
    },
    "5min": {
        "name": "Kratek film (5 min)",
        "shot_count_range": (70, 100),
        "establishing_required": True,
        "hook_seconds": None,
        "slow_start_seconds": None,
        "max_monologue_lines_per_beat": 1,
    },
    "20min": {
        "name": "Anime epizoda (20 min)",
        "shot_count_range": (300, 400),
        "establishing_required": True,
        "hook_seconds": None,
        "slow_start_seconds": 360,
        "max_monologue_lines_per_beat": 1,
    },
}


def get_format_profile(format_id: str) -> dict:
    try:
        return FORMAT_PROFILES[format_id]
    except KeyError:
        raise KeyError(
            f"Unknown format_id {format_id!r} -- known formats: {sorted(FORMAT_PROFILES)}"
        ) from None
