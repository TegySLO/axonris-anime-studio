# outline_tempo.py -- GLOBOKA-ANALIZA-MANGA-MONOLOG-TEMPO-2027-01-01.md,
# section 3+10, acceptance test 1.
#
# Deterministic check only: whoever proposes an episode outline (Showrunner/
# Enshutsu, not built yet) must produce beats that satisfy these rules for
# the chosen format_profile. This module does not call an LLM -- it is the
# gate a proposed outline has to pass, same as shot_spec validates a shot.
from __future__ import annotations

import format_profile

_DEFAULT_MONOLOGUE_LIMIT = 1


def validate_outline_against_format(beats: list[dict], format_id: str) -> list[str]:
    profile = format_profile.get_format_profile(format_id)
    errors: list[str] = []

    for beat in beats:
        lines = beat.get("monologue_lines", 0)
        if lines > profile["max_monologue_lines_per_beat"]:
            errors.append(
                f"beat {beat.get('beat_id', '<missing beat_id>')} has {lines} monologue line(s), "
                f"format {format_id!r} allows at most {profile['max_monologue_lines_per_beat']}"
            )

    if profile["establishing_required"]:
        window = profile["slow_start_seconds"]
        in_window = [b for b in beats if window is None or b.get("start_sec", 0) < window]
        if not any(b.get("is_establishing") for b in in_window):
            where = f"first {window}s" if window else "outline"
            errors.append(f"20min/5min format requires an establishing beat in the {where}, found none")
        if window is not None and not any(b.get("is_silence") for b in in_window):
            errors.append(f"20min format requires at least one silence beat in the first {window}s, found none")
    else:
        if any(b.get("is_establishing") for b in beats):
            errors.append(f"format {format_id!r} forbids an establishing beat -- short format is hook-first")
        hook_seconds = profile["hook_seconds"]
        if hook_seconds is not None and beats:
            first = beats[0]
            if first.get("start_sec", 0) != 0 or first.get("end_sec", 0) > hook_seconds:
                errors.append(f"format {format_id!r} needs a hook within the first {hook_seconds}s, first beat runs past it")

    return errors
