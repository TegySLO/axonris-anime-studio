# settei.py -- Visual Anchor String format validation (Phase 3 of G-1247,
# studio_knowledge/02_settei_character_rules.md). Pure format checking --
# never generates or invents character descriptions; the user supplies
# the content, this only checks it against the immutable-reuse format.
import re

_HEX_TOKEN_RE = re.compile(r"#[0-9a-fA-F]*")
_VALID_HEX_RE = re.compile(r"^#[0-9a-fA-F]{6}$")

MIN_WORDS = 60
MAX_WORDS = 100


def validate_visual_anchor_string(text: str) -> list[str]:
    errors = []

    word_count = len(text.split())
    if word_count < MIN_WORDS or word_count > MAX_WORDS:
        errors.append(
            f"anchor string has {word_count} words; must be {MIN_WORDS}-{MAX_WORDS} words"
        )

    for token in _HEX_TOKEN_RE.findall(text):
        if not _VALID_HEX_RE.match(token):
            errors.append(f"malformed hex color code: '{token}' (must be exactly 6 hex digits)")

    return errors


# G-1254: Krea's Drama Studio and Higgsfield's Cinema Studio 4.0 (per our own
# research) and Gemini's independent review both converge on the same 3-tier
# hybrid, which is also the real anime term this file is named for: Settei
# (character/prop/environment reference sheets, generated once and reused)
# feeding a per-shot Layout (one unique still keyframe per shot, composed
# from the sheets + that shot's own composition). Before this, the pipeline
# only ever produced a VIDEO-motion prompt per shot -- no image existed
# anywhere for a video generator to use as a start frame.

# A keyframe is one still frame: it cannot show a trajectory or physics
# settling over time, so these two slots never belong in an image prompt.
_MOTION_ONLY_SLOTS = ("[SINGLE ACTION TRAJECTORY]", "[SECONDARY PHYSICS]")

_STATIC_7SLOTS = [
    "[CAMERA & LENS]",
    "[SUBJECT & SCREEN AXIS]",
    "[LIGHTING & PALETTE]",
    "[ENVIRONMENT LOCK]",
    "[STABILITY CONSTRAINTS]",
]

_SLOT_RE = re.compile(r"(\[[A-Z &]+\])\s*(.*?)(?=\n\[|\Z)", re.DOTALL)

# G-1254 director review (Blaz): are the drawing style and other technical
# details actually carried consistently between the 3 SEPARATE image calls
# (character sheet, environment sheet, every shot's keyframe)? Before this,
# each builder worded "anime style" slightly differently on its own -- no
# single literal phrase was shared, so nothing guaranteed 3 independent Krea
# calls agree on art style. This is that one shared phrase, used verbatim
# in every image prompt this module produces.
ART_STYLE_LOCK = "cel-shaded anime art style, crisp dark linework, consistent color grading"


def build_character_sheet_prompt(visual_anchor: str) -> str:
    """Tier 0 (Settei): one reusable character reference image prompt,
    generated once per character identity and reused across every shot
    that character appears in. Neutral pose/lighting so it stays usable
    as a reference regardless of a given shot's own camera/lighting."""
    if not visual_anchor or not visual_anchor.strip():
        raise ValueError("visual_anchor is required to build a character sheet prompt")
    return (
        f"character reference turnaround sheet, {ART_STYLE_LOCK}, neutral A-pose, "
        "neutral even studio lighting, plain neutral background, front view, "
        f"no motion, no action: {visual_anchor.strip()}"
    )


def build_environment_sheet_prompt(scene: dict) -> str:
    """Tier 1 (Settei): one reusable environment/establishing reference
    image prompt per scene, generated once and reused by every shot in
    that scene."""
    location = (scene.get("location") or "").strip()
    if not location:
        raise ValueError("scene['location'] is required to build an environment sheet prompt")
    return (
        f"empty establishing environment plate, no characters, no people: {location}. "
        f"{ART_STYLE_LOCK}, no motion"
    )


def extract_image_prompt(shot: dict) -> str:
    """Tier 2 (Layout): this shot's own still-frame image prompt, built
    from the SAME 7-slot text the video stage already compiled -- minus
    the motion-only slots, which a single still frame cannot depict. The
    shared ART_STYLE_LOCK phrase is appended so this call agrees with the
    character/environment sheets it is composited against."""
    prompt = shot.get("prompt") or ""
    kept = [
        f"{slot_name} {body.strip()}"
        for slot_name, body in _SLOT_RE.findall(prompt)
        if slot_name not in _MOTION_ONLY_SLOTS
    ]
    if not kept:
        return ""
    result = "\n".join(kept) + f"\n[ART STYLE] {ART_STYLE_LOCK}"
    # G-1254: the "normal" condition (the common case) adds nothing, so
    # most prompts stay exactly as short as before -- only a deliberate
    # story-driven shift costs one extra, explicit line.
    condition = shot.get("condition", "normal")
    if condition and condition != "normal" and shot.get("color_delta"):
        result += f"\n[COLOR CONDITION] {condition}: {shot['color_delta']}"
    return result


def validate_image_prompt(image_prompt: str) -> list[str]:
    return [f"missing required slot: {slot}" for slot in _STATIC_7SLOTS if slot not in image_prompt]


def determine_ref_mode(shot: dict) -> str:
    """Which keyframe strategy a shot needs, reusing the pipeline's
    EXISTING continuity_mode/axis_reset_neutral_shot fields (G-1248)
    instead of a second, parallel enum:

    - FRAME_CHAIN_FROM_PREVIOUS with no axis reset: the start frame IS the
      previous shot's own rendered last frame -- $0, no image generated.
    - everything else (NEW_SCENE, MATCH_ON_ACTION, or an axis-reset shot):
      nothing safe to carry over, so a fresh still keyframe is generated
      from the character + environment reference sheets.
    """
    if shot.get("continuity_mode") == "FRAME_CHAIN_FROM_PREVIOUS" and not shot.get("axis_reset_neutral_shot"):
        return "carryover_prev_last"
    return "full_keyframe"


def assign_image_refs(scenes: list[dict], shots_by_scene: dict[str, list[dict]]) -> None:
    """Mutates each scene in place with its environment_ref_prompt (Tier 1,
    once per scene), and each of its shots in place with image_prompt
    (Tier 2), ref_mode, and needs_character_ref. is_avant shots are the
    pre-transition character (a different identity than the Visual Anchor,
    which describes only the post-transition protagonist) -- they never
    need the character reference sheet."""
    for scene in scenes:
        scene["environment_ref_prompt"] = build_environment_sheet_prompt(scene)
        for shot in shots_by_scene.get(scene["scene_id"], []):
            shot["image_prompt"] = extract_image_prompt(shot)
            shot["ref_mode"] = determine_ref_mode(shot)
            shot["needs_character_ref"] = not shot.get("is_avant", False)
