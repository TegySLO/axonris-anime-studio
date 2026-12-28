# shot_spec.py -- validation for the Axonris Anime Factory ShotSpec contract
# (tools/anime_studio/studio_knowledge/, grounded in G-1247). Plain dicts,
# no pydantic -- matches this codebase's existing convention (see
# axonris-sub-engine/project_verifier.py and friends).
import json
import re

VALID_RENDER_TIERS = {"HIGGSFIELD_SAKUGA_1080P", "PARALLAX_FREE"}

# G-1252: PARALLAX_FREE pans/zooms ONE frozen still photo -- nothing in
# frame may change shape, pose or state. A fast model (Groq) kept wrongly
# calling a hand lift or a flame igniting "free" because neither reads as
# "a body moving" to it. This is the deterministic backstop so a model's
# wrong judgment call can't reach the render step for $0 to catch.
_FROZEN_PHOTO_VERB_RE = re.compile(
    r"\b("
    r"rais\w*|lift\w*|lower\w*|reach\w*|extend\w*|open\w*|clos\w*|snaps?\s+open|"
    r"blink\w*|turn\w*|walk\w*|step\w*|run\w*|stand(?:s|ing)\s+up|type\w*|tap\w*|writ\w*|"
    r"grasp\w*|grip\w*|smil\w*|burst\w*|ignit\w*|flar\w*|erupt\w*|"
    r"di(?:es|ed|ing)\s+out|extinguish\w*|material\w*|vanish\w*|shatter\w*|"
    r"flash\w*|flicker\w*|darken\w*|cut\w*|power\w*\s+down|short\w*\s+out|"
    r"go(?:es|ing)\s+dark|"
    r"pull\w*|push\w*|grab\w*|fall\w*|explod\w*|break\w*|crack\w*|puls\w*|"
    r"speak\w*|breath\w*|shak\w*|narrow\w*|widen\w*|scurr\w*|glow\w*|"
    r"forg(?:ing|ed|es)\b"  # not bare "forg\w*": would match the prop noun FORGE
    r")\b",
    re.IGNORECASE,
)
VALID_CONTINUITY_MODES = {"NEW_SCENE", "FRAME_CHAIN_FROM_PREVIOUS", "MATCH_ON_ACTION"}
VALID_AXIS_SIDES = {"left", "right"}

# G-1248: a shot's role decides how strict its screen-axis rule is. A shot
# with an actual actor facing a direction (PRIMARY_ACTION, REACTION_HOLD)
# must commit to strict left/right, same as before. A shot with no acting
# subject of its own -- a macro insert, an empty pillow shot, a symbolic
# match-cut -- has nothing to commit a facing direction to.
VALID_SHOT_ROLES = {
    "PRIMARY_ACTION", "INSERT_MACRO", "PILLOW_ENV", "SYMBOLIC_MATCH_CUT", "REACTION_HOLD",
}

# G-1254: grounded in the real anime production role 色指定 (iroshitei) /
# Color Designation -- a FINITE, studio-defined set of named "conditions"
# layered on the locked Settei base palette, never a free-form per-shot
# art decision. "normal" needs nothing extra; any other condition must
# name its explicit delta and the story beat that licenses it, so this
# never becomes an uncontrolled per-shot improvisation.
VALID_CONDITIONS = {"normal", "night", "dusk", "backlit", "flashback", "emotional_high", "danger"}
_RELAXED_AXIS_SHOT_ROLES = {"INSERT_MACRO", "PILLOW_ENV", "SYMBOLIC_MATCH_CUT"}
VALID_AXIS_SIDES_RELAXED = {"left", "right", "center", "none"}
VALID_FACING_DIRS_RELAXED = {"left", "right", "camera", "away", "none"}

# G-1248: short sensory inserts/pillow shots cost real render credits for
# no benefit -- real TV anime studios paint these as BG/Harmony plates
# with a light camera drift instead. Route them to the free tier by
# default unless the shot is long enough to need real motion.
_FREE_TIER_ROLES = {"INSERT_MACRO", "PILLOW_ENV"}
_FREE_TIER_MAX_DURATION_SEC = 2.0

# G-1248 Anti-Monotony Gate: this many long shots in a row with no short
# sensory beat between them reads as flat theatrical pacing, not anime
# rhythm.
_MONOTONY_RUN_LENGTH = 4
_MONOTONY_LONG_SHOT_SEC = 4.0
_MONOTONY_BREAK_ROLES = {"INSERT_MACRO", "REACTION_HOLD", "SYMBOLIC_MATCH_CUT"}

REQUIRED_7SLOTS = [
    "[CAMERA & LENS]",
    "[SUBJECT & SCREEN AXIS]",
    "[SINGLE ACTION TRAJECTORY]",
    "[SECONDARY PHYSICS]",
    "[LIGHTING & PALETTE]",
    "[ENVIRONMENT LOCK]",
    "[STABILITY CONSTRAINTS]",
]


def find_frozen_photo_violation(action_text: str) -> str | None:
    """The matched shape/pose-changing verb in action_text, or None if it
    reads as motionless. Public wrapper so other modules (scene_pipeline.py's
    free-tier cost note) don't reach into the private regex directly."""
    match = _FROZEN_PHOTO_VERB_RE.search(action_text or "")
    return match.group(0) if match else None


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
    elif render_tier == "PARALLAX_FREE":
        verb = find_frozen_photo_violation(shot.get("action") or "")
        if verb:
            errors.append(
                f"render_tier PARALLAX_FREE conflicts with shape/pose-changing action "
                f"verb '{verb}' (fails Frozen-Photo Test; use "
                f"HIGGSFIELD_SAKUGA_1080P or make the subject motionless)"
            )

    continuity_mode = shot.get("continuity_mode")
    if continuity_mode not in VALID_CONTINUITY_MODES:
        errors.append(f"continuity_mode '{continuity_mode}' is not one of {sorted(VALID_CONTINUITY_MODES)}")

    shot_role = shot.get("shot_role", "PRIMARY_ACTION")
    if shot_role not in VALID_SHOT_ROLES:
        errors.append(f"shot_role '{shot_role}' is not one of {sorted(VALID_SHOT_ROLES)}")

    axis = shot.get("screen_axis")
    if not axis:
        errors.append("screen_axis is required")
    elif shot_role in _RELAXED_AXIS_SHOT_ROLES:
        if (axis.get("subject_side") not in VALID_AXIS_SIDES_RELAXED
                or axis.get("facing_direction") not in VALID_FACING_DIRS_RELAXED):
            errors.append(
                f"screen_axis for shot_role '{shot_role}' must use subject_side in "
                f"{sorted(VALID_AXIS_SIDES_RELAXED)} and facing_direction in {sorted(VALID_FACING_DIRS_RELAXED)}"
            )
    elif axis.get("subject_side") not in VALID_AXIS_SIDES or axis.get("facing_direction") not in VALID_AXIS_SIDES:
        errors.append("screen_axis.subject_side and facing_direction must each be 'left' or 'right'")

    condition = shot.get("condition", "normal")
    if condition not in VALID_CONDITIONS:
        errors.append(f"condition '{condition}' is not one of {sorted(VALID_CONDITIONS)}")
    elif condition != "normal":
        if not shot.get("color_delta"):
            errors.append("color_delta is required when condition is not 'normal'")
        if not shot.get("story_trigger"):
            errors.append("story_trigger is required when condition is not 'normal'")

    return errors


# G-1253: a live re-test (Groq, --scenes 2) showed the model can split a
# reincarnation premise into two scenes on paper but still paste a medieval
# [ENVIRONMENT LOCK] onto the pre-transition modern-Earth shot (the developer
# at his keyboard at 03:14 ended up in "a cold, muddy swamp"). Deterministic
# backstop, same shape as the Frozen-Photo Test above.
#
# CRITICAL: neither regex below contains a bare "keyboard" or "screen" --
# our own Visual Anchor gives the boy a "floating runic keyboard screen",
# and that must never be misread as a modern-Earth prop. Only "mechanical
# keyboard" (a real modern-Earth object) counts as modern-only.
_ENV_LOCK_SLOT_RE = re.compile(r"\[ENVIRONMENT LOCK\]\s*(.*?)(?=\n\[|\Z)", re.DOTALL)

_MODERN_EARTH_TOKENS_RE = re.compile(
    r"\b(apartment|bedroom|office|desk\s+lamp|fluorescent|modern\s+room|city\s+street|urban)\b",
    re.IGNORECASE,
)
_MEDIEVAL_WORLD_RE = re.compile(
    r"\b(swamp|mud|muddy|slum|medieval|village|tavern|cobblestone|thatched|alley|shack|hearth|cauldron)\b",
    re.IGNORECASE,
)
_MODERN_EARTH_ONLY_RE = re.compile(
    r"\b(computer|monitor|laptop|pc|desktop|office\s+chair|apartment|bedroom|"
    r"03:14|03:00|3\s*am|coffee\s+mug|fluorescent|mechanical\s+keyboard)\b",
    re.IGNORECASE,
)


def extract_environment_lock(shot: dict) -> str:
    """The [ENVIRONMENT LOCK] text for this shot: the explicit field if the
    caller (or an earlier pipeline stage) set one, else parsed out of the
    compiled 7-slot prompt."""
    explicit = shot.get("environment_lock")
    if explicit:
        return explicit
    match = _ENV_LOCK_SLOT_RE.search(shot.get("prompt") or "")
    return match.group(1).strip() if match else ""


def check_era_environment_coherence(shot: dict) -> list[str]:
    errors = []
    env_lock = extract_environment_lock(shot)
    subject_text = " ".join(filter(None, (
        shot.get("action"), shot.get("start_frame"), shot.get("end_frame"),
    )))

    env_is_modern = bool(_MODERN_EARTH_TOKENS_RE.search(env_lock))
    env_is_medieval = bool(_MEDIEVAL_WORLD_RE.search(env_lock))

    if env_is_modern and env_is_medieval:
        errors.append(
            f"[ENVIRONMENT LOCK] mixes a modern-Earth token with a medieval-world token in one "
            f"location ({env_lock!r}) -- one scene is always exactly one physical world"
        )

    modern_prop = _MODERN_EARTH_ONLY_RE.search(subject_text)
    if modern_prop and env_is_medieval:
        errors.append(
            f"modern-Earth prop/action '{modern_prop.group(0)}' placed inside a medieval/natural "
            f"[ENVIRONMENT LOCK] ({env_lock!r}) -- must belong to the sc00_avant scene with a "
            f"modern interior environment"
        )

    if shot.get("is_avant") and env_is_medieval:
        errors.append(
            f"is_avant shot (pre-transition modern Earth) has a medieval [ENVIRONMENT LOCK] "
            f"({env_lock!r}) -- the scene split did not actually change physical location"
        )

    return errors


def default_render_tier(shot_role: str, duration_sec: float) -> str:
    if shot_role in _FREE_TIER_ROLES and duration_sec <= _FREE_TIER_MAX_DURATION_SEC:
        return "PARALLAX_FREE"
    return "HIGGSFIELD_SAKUGA_1080P"


def check_pacing_rhythm(shots: list[dict]) -> list[str]:
    run_length = 0
    for shot in shots:
        is_long = (shot.get("duration_sec") or 0) >= _MONOTONY_LONG_SHOT_SEC
        is_break = shot.get("shot_role") in _MONOTONY_BREAK_ROLES
        if is_long and not is_break:
            run_length += 1
            if run_length >= _MONOTONY_RUN_LENGTH:
                return [
                    f"Monotonous theatrical pacing: {run_length}+ long shots in a row "
                    "without sensory insert or reaction cut"
                ]
        else:
            run_length = 0
    return []


def check_uniform_shot_duration(shots: list[dict]) -> list[str]:
    """2026-12-27 (Muse 'zadnji krog' review, P0-3): check_pacing_rhythm only
    fires at 4+ long shots in a row, so a short scene whose every shot is
    the exact same duration (the real 3x4.0s metronome Muse found) passes
    silently. Scoped per scene_id -- two different scenes that happen to
    agree on one shot's length each is not a metronome."""
    by_scene: dict[str, list[float]] = {}
    for shot in shots:
        scene_id = shot.get("scene_id")
        if not scene_id:
            continue
        by_scene.setdefault(scene_id, []).append(shot.get("duration_sec") or 0)

    warnings = []
    for scene_id, durations in by_scene.items():
        if len(durations) >= 2 and len(set(durations)) == 1:
            warnings.append(
                f"scene '{scene_id}': all {len(durations)} shots are exactly {durations[0]}s -- "
                "a perfect metronome reads as an AI default, not a directed cut"
            )
    return warnings


_YOIN_HOLD_RATIO = 3.0


def detect_yoin_hold(shots: list[dict]) -> list[str]:
    """G-1256: measured on 3 official clips + sourced via Gemini (pillow
    shot/Burch 1979, ma/Miyazaki, tome-e, yoin, Kohara & Niimi 2013) -- a
    shot held ~3x+ longer than the scene's other shots, at an emotional or
    tactical peak, is a real anime editorial pattern. Informational only:
    not every scene needs one, so this never blocks generation."""
    if len(shots) < 2:
        return []
    durations = [shot.get("duration_sec") or 0 for shot in shots]
    findings = []
    for i, shot in enumerate(shots):
        others = durations[:i] + durations[i + 1:]
        others_mean = sum(others) / len(others) if others else 0
        if others_mean > 0 and durations[i] >= _YOIN_HOLD_RATIO * others_mean:
            findings.append(
                f"{shot.get('shot_id', i)}: held {durations[i]}s, "
                f"{durations[i] / others_mean:.1f}x the other shots' average "
                f"({others_mean:.1f}s) -- likely an intentional yoin/pillow hold"
            )
    return findings


_MIN_SHOTS_FOR_TEN = 2

# studio_knowledge/07_episode_structure_assembly.md rule 2 (transition
# grammar): how a scene cuts INTO the next one is a deliberate choice,
# not Higgsfield's silent hard-cut default.
VALID_SCENE_TRANSITION_TYPES = {"hard_cut", "match_cut", "fade_to_black"}


def validate_scene_transition_type(scene: dict) -> list[str]:
    """Missing transition_type defaults to hard_cut (the common case) and
    is valid; only an explicit, unrecognized value is an error."""
    transition_type = scene.get("transition_type", "hard_cut")
    if transition_type not in VALID_SCENE_TRANSITION_TYPES:
        scene_id = scene.get("scene_id") or "<missing scene_id>"
        return [
            f"scene '{scene_id}' has transition_type '{transition_type}', "
            f"not one of {sorted(VALID_SCENE_TRANSITION_TYPES)}"
        ]
    return []


# 2026-12-27: alongside silent_mouth_postdub (the user dubs their own
# voice later), a scene can opt into tts_generated -- a consistent
# per-character voice_id generated via character_voice_assignment.py/
# Higgsfield TTS, no manual dubbing needed.
VALID_DIALOGUE_MODES = {"silent_mouth_postdub", "tts_generated"}


def validate_dialogue_mode(scene: dict) -> list[str]:
    """Missing dialogue_mode defaults to silent_mouth_postdub (the
    existing, already-shipped convention) and is valid; only an explicit,
    unrecognized value is an error."""
    dialogue_mode = scene.get("dialogue_mode", "silent_mouth_postdub")
    if dialogue_mode not in VALID_DIALOGUE_MODES:
        scene_id = scene.get("scene_id") or "<missing scene_id>"
        return [
            f"scene '{scene_id}' has dialogue_mode '{dialogue_mode}', "
            f"not one of {sorted(VALID_DIALOGUE_MODES)}"
        ]
    return []


def check_minimum_cuts_for_climax(scenes: list[dict], shots: list[dict]) -> list[str]:
    """2026-12-26: check_pacing_rhythm only ever catches too MANY long
    shots in a row (monotony); nothing caught too FEW shots for a scene's
    own dramatic weight. function=="Ten" (the twist/climax, the core beat
    of kishotenketsu per 01_showrunner_dramaturgy.md) is the deterministic
    hook, already present on every scene -- no new field invented. A Ten
    scene that produced zero shots is a different, already-caught failure
    (LLMOutputError/scene_errors), not this check's concern."""
    shot_counts: dict[str, int] = {}
    for shot in shots:
        scene_id = shot.get("scene_id")
        if scene_id:
            shot_counts[scene_id] = shot_counts.get(scene_id, 0) + 1

    warnings = []
    for scene in scenes:
        if scene.get("function") != "Ten":
            continue
        scene_id = scene.get("scene_id")
        count = shot_counts.get(scene_id, 0)
        if 0 < count < _MIN_SHOTS_FOR_TEN:
            warnings.append(
                f"{scene_id}: Ten (climax/twist) scene has only {count} shot(s); "
                f"at least {_MIN_SHOTS_FOR_TEN} is the project's own sourced minimum "
                "for a dramatic peak to read as anime cutting, not a single AI clip"
            )
    return warnings


def validate_7slot_prompt(prompt: str) -> list[str]:
    return [f"missing required slot: {slot}" for slot in REQUIRED_7SLOTS if slot not in prompt]


def validate_director_prompt(prompt: str, expected_characters: list[str] | None = None) -> list[str]:
    """Deterministic guardrail for Higgsfield's own official Kling 4.5
    director format (dialogue scenes, hybrid architecture 2026-12-26) --
    the generic mechanism counterpart of validate_7slot_prompt for the
    OTHER prompt format this pipeline now also writes. Word/char caps are
    the platform's own hard limits (get_preset_instructions("/anime-studio/
    references/direction") section 6/10), not a story-canon choice.

    expected_characters: names (as written in the premise/scene, e.g. the
    story's own cast list) that must each appear in the prompt -- catches
    an LLM silently dropping a named character from the scene (found
    2026-12-26: a generated scene dropped "the old woman" entirely while
    still reading as plausible prose)."""
    errors = []
    if "SOUND." not in prompt and "SOUND " not in prompt:
        errors.append("missing SOUND block")
    if "TALK." not in prompt and "TALK " not in prompt:
        errors.append("missing TALK block (write 'TALK. Nobody speaks.' if no one speaks)")

    words = prompt.split()
    if len(words) > 800:
        errors.append(f"prompt has {len(words)} words; director format caps at 800 words")
    if len(prompt) > 5050:
        errors.append(f"prompt has {len(prompt)} characters; director format caps at 5050")

    for name in expected_characters or []:
        if name not in prompt:
            errors.append(f"expected character {name!r} does not appear in the prompt")

    # A prompt told the model "ONE SHOT, no cuts" while also instructing a
    # hard cut away from the REFERENCE SHEET block -- these two instructions
    # are self-contradictory, and the model resolves the contradiction by
    # keeping the sheet on screen and never performing the shot's own
    # described action. Deterministic from here on instead of relying on
    # memory.
    has_sheet_cutaway = bool(re.search(r"REFERENCE SHEET\.", prompt)) and bool(
        re.search(r"never show the sheet again", prompt, re.IGNORECASE))
    has_one_shot_no_cuts = bool(re.search(r"ONE SHOT,?\s+no cuts", prompt, re.IGNORECASE))
    if has_sheet_cutaway and has_one_shot_no_cuts:
        errors.append(
            "EDITING says 'ONE SHOT, no cuts' while REFERENCE SHEET instructs a hard cut "
            "away from the sheet -- self-contradictory; use '2 shots, hard cuts between "
            "them' instead so the cut away from the sheet is a real shot"
        )
    return errors


def check_prompt_against_world_rules(prompt_text: str, rules_path: str) -> list[str]:
    """G-1257/Muse follow-up: a story's own canon facts (studio_knowledge/00_world_physics.md
    and friends) were only ever injected as prose into the LLM prompt, with nothing checking
    the LLM's (or a human's) own output against them before credits were spent on a real
    image/video generation. The rules themselves are project-local data in a JSON file next
    to the prose doc -- a story's own canon never belongs hardcoded in this shared module,
    which is synced as generic code to every project using this pipeline.

    Rule shape: {"id": str, "trigger": regex, "forbidden": [regex, ...], "required": [regex, ...]}.
    A rule only fires once its trigger regex matches prompt_text. forbidden: any match is a
    violation. required: none matching is a violation (at least one must be present)."""
    try:
        with open(rules_path, encoding="utf-8") as fh:
            rules = json.load(fh).get("rules", [])
    except OSError:
        return []

    errors = []
    for rule in rules:
        if not re.search(rule["trigger"], prompt_text, re.IGNORECASE):
            continue
        for pattern in rule.get("forbidden", []):
            if re.search(pattern, prompt_text, re.IGNORECASE):
                errors.append(f"[{rule['id']}] forbidden pattern {pattern!r} found in prompt")
        required = rule.get("required", [])
        if required and not any(re.search(p, prompt_text, re.IGNORECASE) for p in required):
            errors.append(f"[{rule['id']}] none of the required patterns {required!r} found in prompt")
    return errors


def check_axis_continuity(prev_shot: dict, next_shot: dict) -> list[str]:
    if next_shot.get("continuity_mode") != "FRAME_CHAIN_FROM_PREVIOUS":
        return []
    if next_shot.get("axis_reset_neutral_shot"):
        return []
    # G-1248: an insert/pillow/match-cut shot has no facing subject of its
    # own -- it's a natural editorial bridge, not a continuity break,
    # whichever side of the cut it's on.
    if (prev_shot.get("shot_role") in _RELAXED_AXIS_SHOT_ROLES
            or next_shot.get("shot_role") in _RELAXED_AXIS_SHOT_ROLES):
        return []

    prev_axis = prev_shot.get("screen_axis", {})
    next_axis = next_shot.get("screen_axis", {})
    if prev_axis != next_axis:
        return [
            f"screen axis flips across a frame-chained cut: {prev_axis} -> {next_axis} "
            "(set axis_reset_neutral_shot=True if this is an intentional reset)"
        ]
    return []
