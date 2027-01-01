# foley_library.py -- AUDIO-ODDELEK-SPEC-2027-01-01.md: "foley/efekti
# knjiznica z licencami". Foley/SFX cues (06_seiyuu_foley_audio.md's
# sfx_cues) may only reference an effect that exists in the library and
# carries a valid, open/cleared license -- checked via license_check.py,
# the same rule music_library.py uses for music tracks.
import json

import license_check


def load_foley_library(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def validate_foley_entry(effect_id: str, entry: dict) -> list[str]:
    errors = []
    if not (entry.get("name") or "").strip():
        errors.append(f"foley '{effect_id}' missing required field 'name'")
    errors += license_check.validate_license({**entry, "name": entry.get("name", effect_id)})
    return errors


def validate_foley_library(library: dict) -> list[str]:
    errors = []
    for effect_id, entry in library.items():
        if effect_id.startswith("_"):
            continue
        errors += validate_foley_entry(effect_id, entry)
    return errors


def check_sfx_cue_has_licensed_source(cue: dict, library: dict) -> list[str]:
    effect_id = cue.get("effect_id")
    if effect_id not in library:
        return [f"sfx cue references unknown effect_id '{effect_id}' -- not in foley library"]
    return validate_foley_entry(effect_id, library[effect_id])
