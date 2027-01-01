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


def required_reference_count(duration_sec: float) -> tuple[int, int]:
    if duration_sec > 10:
        raise ValueError(
            f"{duration_sec}s exceeds the 10s single-generation-unit limit -- split into blocks of <=10s each"
        )
    if duration_sec <= 5:
        return (1, 2)
    return (3, 3)


def validate_reference_pack(block: dict) -> list[str]:
    duration = block.get("duration_sec")
    if duration is None:
        return ["block is missing duration_sec -- cannot determine the required reference count"]
    refs = block.get("reference_pack") or []
    try:
        lo, hi = required_reference_count(duration)
    except ValueError as e:
        return [f"{e} (got duration_sec={duration})"]

    errors = []
    if not (lo <= len(refs) <= hi):
        errors.append(f"block needs {lo}-{hi} reference(s) for a {duration}s generation, got {len(refs)}")
    if duration > 5:
        roles = {r.get("role") for r in refs}
        if not {_ROLE_START, _ROLE_END} <= roles:
            errors.append(f"a block over 5s needs START and END reference roles, got {sorted(roles)}")
    return errors


def validate_shot_ready_for_generation(shot: dict) -> list[str]:
    """Acceptance test 3: every shot has a position in the hierarchy AND a
    reference_pack, or it is blocked from generation."""
    return hierarchy.validate_shot_has_position(shot) + validate_reference_pack(shot)
