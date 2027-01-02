# pre_generation_gate.py -- PREGLED-PRED-GENERIRANJEM-2027-01-01.md:
# mechanical checks before any real credit is spent on a generation
# block. Only what's actually deterministic lives here -- face
# consistency, exact notification text, and the sound plan need a
# persona or story content that don't exist yet and are deliberately
# left out (see ODGOVOR-CLAUDE-3).
from __future__ import annotations

import re

_HEX_RE = re.compile(r"#[0-9a-fA-F]{6}")


def check_color_law(text: str, project_profile: dict) -> list[str]:
    approved = {h.lower() for h in project_profile.get("color_law", {})}
    found = {h.lower() for h in _HEX_RE.findall(text)}
    foreign = found - approved
    return [f"color {h} is not in the project's color law {sorted(approved)}" for h in sorted(foreign)]


def check_single_location_per_block(shots: list[dict]) -> list[str]:
    locations = {s.get("location") for s in shots}
    if len(locations) > 1:
        return [f"block spans {len(locations)} locations {sorted(locations)} -- a single generation block must stay in one location"]
    return []


def check_block_shot_angles(shots: list[dict]) -> list[str]:
    """UPDATE-KADRI-KOTI-2027-01-02.md (Yugi): a block's shots (e.g. the
    3-shot action/reaction pattern) must each use a different camera
    angle. The same angle appearing twice in a row means no real cut
    happened -- the project's own definition of a glitch, not a style
    choice -- so it is rejected outright rather than left as advisory."""
    errors = []
    prev_angle = None
    for shot in shots:
        shot_id = shot.get("shot_id") or "<missing shot_id>"
        angle = shot.get("camera_angle")
        if not angle:
            errors.append(f"shot '{shot_id}' has no camera_angle set")
        elif angle == prev_angle:
            errors.append(f"shot '{shot_id}' repeats the previous shot's angle '{angle}' -- same angle twice is a glitch, not a cut")
        prev_angle = angle
    return errors


def check_block_chain_continuity(blocks: list[dict]) -> list[str]:
    errors = []
    for prev, cur in zip(blocks, blocks[1:]):
        if prev.get("end_frame") != cur.get("start_frame"):
            errors.append(
                f"block {cur.get('block_id', '<missing block_id>')}'s start_frame "
                f"({cur.get('start_frame')!r}) does not match the previous block's end_frame "
                f"({prev.get('end_frame')!r}) -- the chain breaks here"
            )
    return errors
