# reference_pack.py -- ANALIZA-REFERENCE-IN-PISATELJ-2026-12-31.md section 2,
# GLOBOKA-ANALIZA section 9, acceptance test 3.
#
# Reference count is a function of generation length, not a fixed number:
# in practice (FeelRooty demo, 28-29 Dec) one reference for a 10 s clip let
# characters drift/disappear; it only worked once START/MID/END were all
# supplied. A block over 10 s is not one generation unit -- split it.
from __future__ import annotations

import hierarchy

_ROLE_START = "start"
_ROLE_END = "end"
_COMPLEX_MINIMUM_REFS = 5
_MANY_CHARACTERS = 3
_MANY_LAYERS = 2


def is_complex_shot(*, character_count: int = 1, movement_speed: str = "normal", layer_count: int = 1) -> bool:
    """GENERIRANJE-OMEJITVE-ORODIJ-2027-01-01.md: complexity is characters,
    movement speed and layers -- not duration alone. Any one factor is
    enough (a single fast-moving character is already error-prone, same
    as three calm characters)."""
    return character_count >= _MANY_CHARACTERS or movement_speed == "fast" or layer_count >= _MANY_LAYERS


def required_reference_count(
    duration_sec: float, *, character_count: int = 1, movement_speed: str = "normal", layer_count: int = 1,
) -> tuple[int, int | None]:
    if duration_sec > 10:
        raise ValueError(
            f"{duration_sec}s exceeds the 10s single-generation-unit limit -- split into blocks of <=10s each"
        )
    if is_complex_shot(character_count=character_count, movement_speed=movement_speed, layer_count=layer_count):
        # "vsak lik posebej, lokacija posebej, rekvizit posebej, stil anchor"
        # -- one reference per character plus per extra layer plus a style
        # anchor, floored at the report's own "5+ slik" minimum.
        minimum = max(_COMPLEX_MINIMUM_REFS, character_count + layer_count + 1)
        return (minimum, None)
    if duration_sec <= 5:
        return (1, 2)
    return (3, 3)


def check_shot_complexity(shot: dict) -> list[str]:
    """Advisory: a shot complex enough to need more references than a
    short block can reasonably hold should be split instead of stacked
    with references."""
    character_count = shot.get("character_count", 1)
    layer_count = shot.get("layer_count", 1)
    movement_speed = shot.get("movement_speed", "normal")
    if not is_complex_shot(character_count=character_count, movement_speed=movement_speed, layer_count=layer_count):
        return []
    minimum = max(_COMPLEX_MINIMUM_REFS, character_count + layer_count + 1)
    if minimum >= 8:
        return [
            f"shot {shot.get('shot_id', '<missing shot_id>')} is too complex for one block "
            f"({character_count} characters, {movement_speed} movement, {layer_count} layers would need "
            f"{minimum}+ references) -- split the shot instead of stacking more references onto it"
        ]
    return []


def validate_reference_pack(block: dict) -> list[str]:
    duration = block.get("duration_sec")
    if duration is None:
        return ["block is missing duration_sec -- cannot determine the required reference count"]
    refs = block.get("reference_pack") or []
    try:
        lo, hi = required_reference_count(
            duration,
            character_count=block.get("character_count", 1),
            movement_speed=block.get("movement_speed", "normal"),
            layer_count=block.get("layer_count", 1),
        )
    except ValueError as e:
        return [f"{e} (got duration_sec={duration})"]

    errors = []
    if len(refs) < lo or (hi is not None and len(refs) > hi):
        want = f"at least {lo}" if hi is None else f"{lo}-{hi}"
        errors.append(f"block needs {want} reference(s) for a {duration}s generation, got {len(refs)}")
    if duration > 5:
        roles = {r.get("role") for r in refs}
        if not {_ROLE_START, _ROLE_END} <= roles:
            errors.append(f"a block over 5s needs START and END reference roles, got {sorted(roles)}")
    return errors


def validate_shot_ready_for_generation(shot: dict) -> list[str]:
    """Acceptance test 3: every shot has a position in the hierarchy AND a
    reference_pack, or it is blocked from generation."""
    return hierarchy.validate_shot_has_position(shot) + validate_reference_pack(shot)
