# shot_spec.py -- validation for the Axonris Anime Factory ShotSpec contract
# (tools/anime_studio/studio_knowledge/, grounded in G-1247). Plain dicts,
# no pydantic -- matches this codebase's existing convention (see
# axonris-sub-engine/project_verifier.py and friends).

VALID_RENDER_TIERS = {"HIGGSFIELD_SAKUGA_1080P", "PARALLAX_FREE"}
VALID_CONTINUITY_MODES = {"NEW_SCENE", "FRAME_CHAIN_FROM_PREVIOUS", "MATCH_ON_ACTION"}
VALID_AXIS_SIDES = {"left", "right"}

REQUIRED_7SLOTS = [
    "[CAMERA & LENS]",
    "[SUBJECT & SCREEN AXIS]",
    "[SINGLE ACTION TRAJECTORY]",
    "[SECONDARY PHYSICS]",
    "[LIGHTING & PALETTE]",
    "[ENVIRONMENT LOCK]",
    "[STABILITY CONSTRAINTS]",
]


def validate_shot_spec(shot: dict) -> list[str]:
    errors = []

    if not shot.get("shot_id"):
        errors.append("shot_id is required")

    duration = shot.get("duration_sec")
    if duration is None or duration <= 0:
        errors.append("duration_sec must be a positive number")

    render_tier = shot.get("render_tier")
    if render_tier not in VALID_RENDER_TIERS:
        errors.append(f"render_tier '{render_tier}' is not one of {sorted(VALID_RENDER_TIERS)}")

    continuity_mode = shot.get("continuity_mode")
    if continuity_mode not in VALID_CONTINUITY_MODES:
        errors.append(f"continuity_mode '{continuity_mode}' is not one of {sorted(VALID_CONTINUITY_MODES)}")

    axis = shot.get("screen_axis")
    if not axis:
        errors.append("screen_axis is required")
    elif axis.get("subject_side") not in VALID_AXIS_SIDES or axis.get("facing_direction") not in VALID_AXIS_SIDES:
        errors.append("screen_axis.subject_side and facing_direction must each be 'left' or 'right'")

    return errors


def validate_7slot_prompt(prompt: str) -> list[str]:
    return [f"missing required slot: {slot}" for slot in REQUIRED_7SLOTS if slot not in prompt]


def check_axis_continuity(prev_shot: dict, next_shot: dict) -> list[str]:
    if next_shot.get("continuity_mode") != "FRAME_CHAIN_FROM_PREVIOUS":
        return []
    if next_shot.get("axis_reset_neutral_shot"):
        return []

    prev_axis = prev_shot.get("screen_axis", {})
    next_axis = next_shot.get("screen_axis", {})
    if prev_axis != next_axis:
        return [
            f"screen axis flips across a frame-chained cut: {prev_axis} -> {next_axis} "
            "(set axis_reset_neutral_shot=True if this is an intentional reset)"
        ]
    return []
