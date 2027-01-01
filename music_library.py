# music_library.py -- AUDIO-ODDELEK-SPEC-2027-01-01.md: "glasba motiv
# hladen/topel". Every track needs a recorded, open/cleared license
# (license_check.py, same rule as foley_library.py) and a motif tag so a
# scene/world-state can be matched to the right track (KNJIGA-GLASOV.md:
# "hladen svet" for the current canon track -- no "topel" track chosen
# yet, which is exactly what pick_motif_for_world_state surfaces as an
# empty result instead of silently picking something wrong).
import json

import license_check

_VALID_MOTIFS = {"hladen", "topel"}


def load_music_library(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def validate_music_entry(track_id: str, entry: dict) -> list[str]:
    errors = []
    for field in ("title", "author"):
        if not (entry.get(field) or "").strip():
            errors.append(f"music '{track_id}' missing required field '{field}'")
    motif = entry.get("motif")
    if not motif:
        errors.append(f"music '{track_id}' missing required field 'motif' (must be one of {sorted(_VALID_MOTIFS)})")
    elif motif not in _VALID_MOTIFS:
        errors.append(f"music '{track_id}' motif '{motif}' must be one of {sorted(_VALID_MOTIFS)}")
    errors += license_check.validate_license({**entry, "name": entry.get("title", track_id)})
    return errors


def validate_music_library(library: dict) -> list[str]:
    errors = []
    for track_id, entry in library.items():
        if track_id.startswith("_"):
            continue
        errors += validate_music_entry(track_id, entry)
    return errors


def pick_motif_for_world_state(motif: str, library: dict) -> list[str]:
    return [
        track_id for track_id, entry in library.items()
        if not track_id.startswith("_") and entry.get("motif") == motif
    ]
