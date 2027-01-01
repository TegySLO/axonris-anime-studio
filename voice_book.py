# voice_book.py -- AUDIO-ODDELEK-SPEC-2027-01-01.md: "knjiga glasov
# (lik/glas/kdo posname/obdelava/primeri)". Structured version of
# projekt/audio/KNJIGA-GLASOV.md. channel follows monologue.py's two-
# channel split (monologue = post-dub, mouth still; dialogue = mouth
# moves, via shot_spec.VALID_DIALOGUE_MODES). A value of "undetermined"
# is never a silent pass -- it surfaces as an open decision for Yugi,
# same as KNJIGA-GLASOV.md's own "se ni doloceno, vprasati Yugija" notes.
import json

import shot_spec

_REQUIRED_FIELDS = ("channel", "voice_source", "examples")
_VALID_CHANNELS = {"monologue", "dialogue", "undetermined"}
_UNDETERMINED_VALUES = {"undetermined", "se ni doloceno"}


def load_voice_book(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def check_voice_book_entry(character: str, entry: dict) -> dict:
    errors = []
    needs_decision = []

    for field in _REQUIRED_FIELDS:
        if field not in entry:
            errors.append(f"voice book entry '{character}' missing field '{field}'")

    channel = entry.get("channel")
    if channel is not None and channel not in _VALID_CHANNELS and channel not in _UNDETERMINED_VALUES:
        errors.append(f"voice book entry '{character}' has channel '{channel}', not one of {sorted(_VALID_CHANNELS)}")
    elif (channel or "").strip().lower() in _UNDETERMINED_VALUES:
        needs_decision.append(f"voice book entry '{character}' field 'channel' needs Yugi's decision")

    voice_source = entry.get("voice_source")
    if (voice_source or "").strip().lower() in _UNDETERMINED_VALUES:
        needs_decision.append(f"voice book entry '{character}' field 'voice_source' needs Yugi's decision")

    if channel == "dialogue":
        dialogue_mode = entry.get("dialogue_mode")
        if not dialogue_mode:
            errors.append(f"voice book entry '{character}' has channel 'dialogue' but no 'dialogue_mode'")
        elif dialogue_mode not in shot_spec.VALID_DIALOGUE_MODES:
            errors.append(
                f"voice book entry '{character}' has dialogue_mode '{dialogue_mode}', "
                f"not one of {sorted(shot_spec.VALID_DIALOGUE_MODES)}"
            )

    return {"errors": errors, "needs_decision": needs_decision}


def check_no_pitch_speed_override(entry: dict, tts_request: dict) -> list[str]:
    """KNJIGA-GLASOV.md: mlajsi Axonris' Chip placeholder is explicitly
    "brez pitch/speed sprememb" -- a TTS request for a pitch_speed_locked
    character must not carry pitch/speed overrides."""
    if not entry.get("pitch_speed_locked"):
        return []
    return [
        f"voice is pitch_speed_locked but the request sets '{field}'"
        for field in ("pitch", "speed") if field in tts_request
    ]


def check_voice_book(book: dict) -> dict:
    all_errors = []
    all_needs_decision = []
    for character, entry in book.items():
        if character.startswith("_"):
            continue
        result = check_voice_book_entry(character, entry)
        all_errors += result["errors"]
        all_needs_decision += result["needs_decision"]
    return {"errors": all_errors, "needs_decision": all_needs_decision}
