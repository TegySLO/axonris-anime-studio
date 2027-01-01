# review_gates.py -- VODENJE-UPORABNIKA-VRATA-PREGLEDA-2027-01-01.md:
# nothing reaches the user until it passes these gates. Runs the
# deterministic checks together (tempo/hierarchy via outline_tempo,
# monologue budget+exposition, character depth) so a proposed episode is
# judged as a whole, not module by module with nobody combining the
# results -- exactly the "islands" risk ODGOVOR-MUSE-NA-CLAUDE flagged.
from __future__ import annotations

import character_depth
import monologue
import outline_tempo


def run_review_gates(beats: list[dict], format_id: str, characters: list[dict]) -> dict:
    tempo_errors = outline_tempo.validate_outline_against_format(beats, format_id)

    monologue_warnings: list[str] = []
    for beat in beats:
        for line in beat.get("monologue") or []:
            monologue_warnings.extend(monologue.check_exposition_lexicon(line.get("line", "")))

    character_errors = {
        c.get("name", "<unnamed>"): errs
        for c in characters
        if (errs := character_depth.check_character_depth(c))
    }

    return {
        "ok": not tempo_errors and not monologue_warnings and not character_errors,
        "tempo_errors": tempo_errors,
        "monologue_warnings": monologue_warnings,
        "character_errors": character_errors,
    }
