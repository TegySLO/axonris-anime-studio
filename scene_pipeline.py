# scene_pipeline.py -- Phase 6 of G-1247: the part that actually WRITES an
# episode. Chains the studio personas over an LLM, scene by scene:
#
#   showrunner   premise + Visual Anchor  -> written scenes (one call per episode)
#   ekonte       one scene                -> 1-3 shots with Start/End frames
#   sakuga       one shot                 -> camera, lens, axis, continuity, duration
#   video_prompt one shot                 -> the seven prompt slots
#
# Every step is checked by the existing validators; a failure goes back to the
# persona that caused it once, with the exact errors. No Higgsfield call is
# made here -- the result is something to read and approve first
# (production_bible.py turns it into markdown).
#
# Things the LLM is deliberately NOT trusted with, because the studio docs
# require them to be identical everywhere: the Visual Anchor (human-written,
# inserted verbatim), shot ids, slot headers and the screen-axis sentence.
import collections
import json
import math
import os
import re

import persona_prompt
import pipeline
import settei
import shot_spec

SCENE_FUNCTIONS = ("Ki", "Sho", "Ten", "Ketsu")
SHOT_SIZES = ("WIDE", "MEDIUM", "CLOSE_UP", "EXTREME_CLOSE_UP")
MAX_SHOTS_PER_SCENE = 3
MIN_SCENARIO_WORDS = 60  # 80-150 are asked for
MIN_SHOT_SEC, MAX_SHOT_SEC = 2.0, 5.0
MIN_PROMPT_WORDS, MAX_PROMPT_WORDS = 50, 95  # doc 05 asks for 60-80; small tolerance

# Real sourced anime pacing data (see studio_knowledge/04_sakuga_cinematography.md):
# a Ten (climax/twist) scene read as a single AI video-clip, not anime cutting,
# when it got only 1 shot -- this threshold is enforced in the loop, via
# _ask's existing retry, not just reported afterwards.
_MIN_SHOTS_FOR_CLIMAX = 2

SLOT_KEYS = {
    "camera_lens": "[CAMERA & LENS]",
    "subject": "[SUBJECT & SCREEN AXIS]",
    "single_action": "[SINGLE ACTION TRAJECTORY]",
    "secondary_physics": "[SECONDARY PHYSICS]",
    "lighting_palette": "[LIGHTING & PALETTE]",
    "environment_lock": "[ENVIRONMENT LOCK]",
    "stability": "[STABILITY CONSTRAINTS]",
}

_PLACEHOLDER_RE = re.compile(r"\b(tbd|todo|placeholder|lorem ipsum)\b|^\W*$|<[^>]+>|^\s*\.\.\.", re.IGNORECASE)
_HEX_RE = re.compile(r"#[0-9a-fA-F]{6}\b")

_JSON_RULE = "Answer in English with ONE valid JSON object and nothing else (no markdown, no comments)."


class LLMOutputError(RuntimeError):
    """The model answered twice and neither answer was usable."""


# -- LLM plumbing -------------------------------------------------------------
#
# This standalone package has one model tier, not the Main Engine's
# local/cloud routing -- llm_tier is kept as a parameter through the rest of
# this file (so the persona call sites below don't need touching) but is not
# used here. Set OPENAI_MODEL in your environment if you want a specific
# model; see llm_client.py.

import llm_client


def _complete(messages: list[dict], llm_tier: str) -> str:
    return llm_client.complete(messages)


def _parse_object(raw: str, list_key: str | None) -> tuple[dict | None, list[str]]:
    try:
        data = json.loads(llm_client.clean_json_content(raw))
    except ValueError as e:
        return None, [f"response is not valid JSON: {e}"]
    if list_key and isinstance(data, list):
        data = {list_key: data}  # local models often drop the wrapper around a good list
    if isinstance(data, list) and len(data) == 1:
        data = data[0]
    if not isinstance(data, dict):
        return None, [f"response must be a JSON object, got {type(data).__name__}"]
    return data, []


def _ask(persona: str, task: str, check, knowledge_dir: str, lessons_path: str, llm_tier: str,
         list_key: str | None = None):
    """One persona call plus at most one self-correction.

    `check(data)` returns (value, errors, notes). Errors make the answer
    unusable or invalid; notes are house-style misses worth one retry but not
    worth rejecting the shot. Returns the better attempt's (value, errors,
    notes). Raises LLMOutputError if no attempt produced a value at all.
    """
    messages = [
        {"role": "system", "content": persona_prompt.build_persona_prompt(persona, knowledge_dir, lessons_path)},
        {"role": "user", "content": f"{task}\n\n{_JSON_RULE}"},
    ]
    best = None
    for _attempt in range(2):
        raw = _complete(messages, llm_tier)
        data, errors = _parse_object(raw, list_key)
        value, notes = None, []
        if data is not None:
            value, errors, notes = check(data)
        candidate = (value, errors, notes)
        if best is None or _rank(candidate) < _rank(best):
            best = candidate
        if not errors and not notes:
            break
        problems = "\n".join(f"- {p}" for p in errors + notes)
        messages = messages[:2] + [
            {"role": "assistant", "content": raw},
            {"role": "user", "content": "Your answer was rejected for these exact reasons:\n"
                                        f"{problems}\nFix them and return the complete corrected object. {_JSON_RULE}"},
        ]
    if best[0] is None:
        raise LLMOutputError(f"{persona}: unusable answer after a retry: {'; '.join(best[1])}")
    return best


def _rank(candidate) -> tuple:
    value, errors, notes = candidate
    return (value is None, len(errors), len(notes))


def _text(value) -> str:
    return value.strip() if isinstance(value, str) else ""


def _is_filled(value) -> bool:
    return bool(_text(value)) and not _PLACEHOLDER_RE.search(_text(value))


def _truthy_flag(value) -> bool:
    """For safety flags (pre_reveal, is_avant) where a false negative is
    the dangerous direction (Muse review, 2026-12-27, P6): a model answering
    the JSON boolean true as the string "true" or as 1 must still count,
    not silently fail `is True` and fall through to the unsafe default."""
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value == 1
    if isinstance(value, str):
        return value.strip().lower() == "true"
    return False


def _palette_rule(visual_anchor: str, exclude: frozenset[str] | set[str] = frozenset()) -> str:
    """exclude lets a caller keep a story's reveal-only signature color(s)
    (e.g. a power that doesn't exist yet in an avant/pre-reveal shot) out of
    the allowed list. Empty by default, so a story with no such split sees
    no change in behavior."""
    excluded_lower = {c.lower() for c in exclude}
    colors = [c for c in dict.fromkeys(_HEX_RE.findall(visual_anchor)) if c.lower() not in excluded_lower]
    if not colors:
        return "Name light colors in words; do not write hex codes."
    return f"The only hex codes you may write are {', '.join(colors)}; name any other light color in words."


def _missing(item: dict, keys: tuple, label: str) -> list[str]:
    return [f"{label}: '{k}' must be specific text" for k in keys if not _is_filled(item.get(k))]


def _object_list(data: dict, key: str) -> list[dict] | None:
    items = data.get(key)
    if isinstance(items, list) and items and all(isinstance(i, dict) for i in items):
        return items
    return None


# -- Showrunner: premise -> scenes --------------------------------------------

def generate_scene_breakdown(premise: str, visual_anchor: str, num_scenes: int, knowledge_dir: str,
                             lessons_path: str, llm_tier: str = "tier_1") -> list[dict]:
    """Write the episode's scenes. Raises LLMOutputError rather than returning
    a breakdown with missing scenes or fields."""
    if not premise.strip():
        raise ValueError("premise is empty")
    if num_scenes < 1:
        raise ValueError("num_scenes must be at least 1")

    ten_rule = ("At least one scene must be the Ten (the unexpected turn). " if num_scenes > 1 else "")
    # G-1253: a live re-test (Groq) merged a reincarnation premise's two
    # physical worlds into one scene. Ask for an explicit structured
    # is_avant flag so a fast model can't silently skip the split; the
    # deterministic error below (and pipeline.check_avant_split downstream
    # over the finished shots) is the backstop if it still does.
    requires_avant = num_scenes > 1 and pipeline.requires_avant_scene(premise)
    avant_rule = (
        "This premise describes a transition between two physically different worlds (for example a "
        'death followed by waking up elsewhere). Mark every scene set in the FIRST (pre-transition) '
        'world with "is_avant": true and every other scene with "is_avant": false. An is_avant scene\'s '
        "\"location\" must be a different physical place than every non-avant scene's location. "
        if requires_avant else ""
    )
    task = f"""Write the scenario for an episode of exactly {num_scenes} scene(s).

PREMISE (written by the author -- this is canon):
{premise}

VISUAL ANCHOR (approved look -- never change or contradict it):
{visual_anchor}

Dramatize only what the premise supports. Do not invent named characters, world rules or backstory; if the
story needs a decision the premise does not make, put it in "open_questions" for the author instead.
Cover the premise's events in order, keeping each cause and effect as the author wrote it.
Each scene has exactly one dramatic function: Ki, Sho, Ten or Ketsu. {ten_rule}{avant_rule}Later scenes must
follow from earlier ones.

Return:
{{"scenes": [{{
  "title": "short title",
  "function": "Ki",
  "purpose": "the one emotional or story change this scene causes",
  "location": "where, and time of day",
  "is_avant": false,
  "scenario": "the written scene",
  "dialogue": [{{"speaker": "name", "line": "spoken line", "emotion": "how it's delivered"}}],
  "open_questions": ["question for the author"]
}}]}}
"scenario" is the full written scene, not a summary: 80-150 words, present tense, beat by beat, only what is seen
and heard. "dialogue" and "open_questions" may be empty lists. Every "dialogue" entry needs a real, specific
"emotion" delivery note (not a single generic word like "happy") -- a scene whose voice is later generated
cannot be voiced without one."""

    def check(data):
        scenes = _object_list(data, "scenes")
        if scenes is None:
            return None, ["'scenes' must be a non-empty list of objects"], []
        errors, notes = [], []
        if len(scenes) != num_scenes:
            errors.append(f"expected exactly {num_scenes} scenes, got {len(scenes)}")
        result = []
        for i, scene in enumerate(scenes, 1):
            label = f"scene {i}"
            errors += _missing(scene, ("title", "purpose", "location", "scenario"), label)
            function = _text(scene.get("function")).replace("ō", "o").capitalize()
            if function not in SCENE_FUNCTIONS:
                errors.append(f"{label}: 'function' must be one of {', '.join(SCENE_FUNCTIONS)}")
            dialogue = scene.get("dialogue") or []
            if not (isinstance(dialogue, list) and all(
                    isinstance(d, dict) and _is_filled(d.get("speaker")) and _is_filled(d.get("line"))
                    for d in dialogue)):
                errors.append(f"{label}: every 'dialogue' entry needs a 'speaker' and a 'line'")
            elif not all(_is_filled(d.get("emotion")) for d in dialogue):
                errors.append(f"{label}: every 'dialogue' entry needs a real, specific 'emotion' delivery note")
            words = len(_text(scene.get("scenario")).split())
            warnings = []
            if words < MIN_SCENARIO_WORDS:
                warnings.append(f"scenario is only {words} words, a summary rather than a written scene")
            notes += [f"{label}: {w}; write 80-150 words" for w in warnings]
            questions = scene.get("open_questions") or []
            result.append({
                "scene_id": f"sc{i:02d}",
                "title": _text(scene.get("title")),
                "function": function,
                "purpose": _text(scene.get("purpose")),
                "location": _text(scene.get("location")),
                "is_avant": _truthy_flag(scene.get("is_avant")),
                "scenario": _text(scene.get("scenario")),
                "dialogue": dialogue,
                "open_questions": [q for q in questions if _text(q)] if isinstance(questions, list) else [],
                "warnings": warnings,
            })
        if num_scenes > 1 and not any(s["function"] == "Ten" for s in result):
            errors.append("no scene has the function Ten (the unexpected turn)")
        if requires_avant:
            avant_scenes = [s for s in result if s["is_avant"]]
            post_scenes = [s for s in result if not s["is_avant"]]
            if not avant_scenes:
                errors.append(
                    "premise describes a death/reincarnation transition but no scene has is_avant=True "
                    "(missing a separate pre-transition scene)"
                )
            if not post_scenes:
                errors.append(
                    "premise describes a death/reincarnation transition but every scene has is_avant=True "
                    "(missing the post-transition scene)"
                )
            if avant_scenes and post_scenes:
                avant_locs = {s["location"] for s in avant_scenes}
                post_locs = {s["location"] for s in post_scenes}
                if avant_locs & post_locs:
                    errors.append(
                        "AVANT (pre-transition) and post-transition scenes share an identical location "
                        f"({sorted(avant_locs & post_locs)}) -- they must be two different physical worlds"
                    )
        # A half-right breakdown is not something to build shots on.
        return (None if errors else result), errors, notes

    scenes, _errors, _notes = _ask(
        "showrunner", task, check, knowledge_dir, lessons_path, llm_tier, list_key="scenes")
    return scenes


# -- E-konte: scene -> shots --------------------------------------------------

# A real climax/setup-payoff scene can need more shots than one
# MAX_SHOTS_PER_SCENE-capped ekonte call carries (Muse comparative review,
# PRIMERJAVA-MUSE-SCENARIJ.md, 2026-12-27: an 8-9 shot Ten scene was
# rejected outright). _storyboard asks in several capped batches instead;
# this ceiling bounds the LLM-call cost of doing so (Muse audit F1).
_MAX_STORYBOARD_BATCHES = 3


def _storyboard(scene: dict, visual_anchor: str, knowledge_dir: str, lessons_path: str, llm_tier: str) -> list[dict]:
    scene_dialogue = scene.get("dialogue") or []
    # One line of dialogue is a floor of one shot to speak it in; a Ten
    # scene additionally needs at least _MIN_SHOTS_FOR_CLIMAX regardless of
    # dialogue (see is_climax below).
    needed = max(_MIN_SHOTS_FOR_CLIMAX if scene.get("function") == "Ten" else 1, len(scene_dialogue))
    num_batches = min(_MAX_STORYBOARD_BATCHES, -(-needed // MAX_SHOTS_PER_SCENE))  # ceil division

    all_boards: list[dict] = []
    assigned_dialogue: list[dict] = []
    for batch_index in range(num_batches):
        remaining_dialogue = [d for d in scene_dialogue if d not in assigned_dialogue]
        is_climax = scene.get("function") == "Ten" and batch_index == 0
        is_final_batch = batch_index == num_batches - 1
        try:
            boards = _storyboard_batch(scene, visual_anchor, knowledge_dir, lessons_path, llm_tier,
                                        prior_boards=all_boards, remaining_dialogue=remaining_dialogue,
                                        require_climax_minimum=is_climax, is_final_batch=is_final_batch)
        except LLMOutputError:
            # The first batch failing outright means the scene could not be
            # broken into shots at all -- propagate, same contract as
            # before batching existed. A LATER batch failing (cost ceiling,
            # model giving up) still leaves the shots already written usable.
            if batch_index == 0:
                raise
            break
        if not boards:
            break
        all_boards += boards
        for b in boards:
            assigned_dialogue += b["dialogue"]
        if len(all_boards) >= needed:
            break
    return all_boards


def _storyboard_batch(scene: dict, visual_anchor: str, knowledge_dir: str, lessons_path: str, llm_tier: str, *,
                       prior_boards: list[dict], remaining_dialogue: list[dict],
                       require_climax_minimum: bool, is_final_batch: bool) -> list[dict]:
    """One ekonte call for up to MAX_SHOTS_PER_SCENE shots, continuing
    after any prior_boards already produced for this scene and assigning
    only from remaining_dialogue (lines already placed in an earlier
    batch are not offered again)."""
    # A Ten scene's own check() below rejects fewer than _MIN_SHOTS_FOR_CLIMAX
    # shots and triggers a retry -- asking for that minimum on the FIRST
    # attempt avoids wasting that retry whenever the model would otherwise
    # have picked just one shot.
    min_shots = _MIN_SHOTS_FOR_CLIMAX if require_climax_minimum else 1
    continuity = ""
    if prior_boards:
        continuity = (f"\n\nShots already written for this scene (continue from here, screen order, "
                       f"do not repeat them):\n"
                       f"{json.dumps([{'action': b['action'], 'end_frame': b['end_frame']} for b in prior_boards], ensure_ascii=False, indent=2)}")
    task = f"""Break this scene into {min_shots} to {MAX_SHOTS_PER_SCENE} shots, in screen order.

SCENE:
{json.dumps({k: v for k, v in scene.items() if k not in ("warnings", "open_questions", "dialogue")}, ensure_ascii=False, indent=2)}

DIALOGUE LEFT TO PLACE (only these lines are still unassigned; assign from this list only, never invent, never
reuse a line already written into an earlier shot):
{json.dumps(remaining_dialogue, ensure_ascii=False, indent=2)}{continuity}

VISUAL ANCHOR (fixed look, do not alter):
{visual_anchor}

One shot is 2-5 seconds and contains ONE physical action, covering only one phase: anticipation, impact or
follow-through. A scene with several events needs several shots; pick the most important ones. The start and end frame must be clearly
different states of the same action, so the movement between them is obvious. Add nothing that is not in the scene.

Return:
{{"shots": [{{
  "action": "the single physical action",
  "start_frame": "what the first frame shows: pose and composition",
  "end_frame": "what the last frame shows: pose and composition",
  "anchor_subject_visible": true,
  "pre_reveal": false,
  "dialogue": [{{"speaker": "name", "line": "spoken line", "emotion": "how it's delivered"}}]
}}]}}
"anchor_subject_visible" is false only when nothing described in the Visual Anchor is in the shot.
"pre_reveal" is true only when the scene itself shows the character GAINING some signature equipment or
power that the Visual Anchor already describes (so this shot happens before that moment) -- almost
always false; most scenes are entirely before or entirely after the gain, which is_avant/the scene
breakdown already handles.
A dialogue entry only needs "channel": "on_screen_text" when its "speaker" is not a character who speaks
out loud -- a terminal, a sign, a caption, text on a screen. Carry that key over verbatim from DIALOGUE LEFT
TO PLACE if it is already there; never add it to a line a character actually says.
"dialogue" assigns each shot's spoken lines from DIALOGUE LEFT TO PLACE only, copied word for word -- never
split, never duplicated, never invented, never paraphrased, never a line from the "already written" list
above. A shot with no speech gets an empty list. Carry over "emotion" from DIALOGUE LEFT TO PLACE verbatim
if it has one; a line with no "emotion" there still needs a real, specific delivery note here (not a
single generic word), since a tts_generated scene cannot be voiced without one."""

    def check(data):
        shots = _object_list(data, "shots")
        if shots is None:
            return None, ["'shots' must be a non-empty list of objects"], []
        errors = []
        if len(shots) > MAX_SHOTS_PER_SCENE:
            errors.append(f"at most {MAX_SHOTS_PER_SCENE} shots per scene, got {len(shots)}")
        if require_climax_minimum and len(shots) < _MIN_SHOTS_FOR_CLIMAX:
            errors.append(
                f"this is a Ten (climax/twist) scene, the core beat of the story -- it needs "
                f"at least {_MIN_SHOTS_FOR_CLIMAX} shots to read as anime cutting, not a single AI clip, "
                f"got {len(shots)}")
        shot_dialogues = []
        for i, shot in enumerate(shots, 1):
            errors += _missing(shot, ("action", "start_frame", "end_frame"), f"shot {i}")
            if _is_filled(shot.get("start_frame")) and _text(shot["start_frame"]) == _text(shot.get("end_frame")):
                errors.append(f"shot {i}: start_frame and end_frame are identical, so there is no movement")
            raw_dialogue = shot.get("dialogue") or []
            if not (isinstance(raw_dialogue, list) and all(
                    isinstance(d, dict) and _is_filled(d.get("speaker")) and _is_filled(d.get("line"))
                    for d in raw_dialogue)):
                errors.append(f"shot {i}: every 'dialogue' entry needs a 'speaker' and a 'line'")
                raw_dialogue = []
            elif not all(_is_filled(d.get("emotion")) for d in raw_dialogue):
                errors.append(f"shot {i}: every 'dialogue' entry needs a real, specific 'emotion' delivery note")
            shot_dialogues.append([
                {"speaker": _text(d["speaker"]), "line": _text(d["line"]),
                 **({"emotion": _text(d["emotion"])} if _is_filled(d.get("emotion")) else {}),
                 **({"channel": _text(d["channel"])} if _is_filled(d.get("channel")) else {})}
                for d in raw_dialogue
            ])
        # What's said must match what's shown: every assigned line must
        # actually be one of this batch's remaining lines, never invented
        # and never one already placed in an earlier batch.
        if not errors:
            pool = collections.Counter(
                (_text(d.get("speaker")), _text(d.get("line"))) for d in remaining_dialogue)
            shot_lines = collections.Counter(
                (d["speaker"], d["line"]) for sd in shot_dialogues for d in sd)
            for key, extra in (shot_lines - pool).items():
                errors.append(
                    f"dialogue '{key[1]}' ({key[0]}) assigned to a shot but not in the unassigned pool "
                    f"(invented, or already placed in an earlier shot), {extra}x")
            # A line left over after the LAST batch has no further batch to
            # catch it in -- that is a real drop, not just "not yet". An
            # earlier batch is allowed to leave lines for the next one.
            if is_final_batch:
                for key, missing in (pool - shot_lines).items():
                    errors.append(f"dialogue '{key[1]}' ({key[0]}) never assigned to a shot, {missing}x")
        boards = [{
            "action": _text(s.get("action")),
            "start_frame": _text(s.get("start_frame")),
            "end_frame": _text(s.get("end_frame")),
            # Anything but an explicit false keeps the anchor in the prompt.
            "anchor_subject_visible": s.get("anchor_subject_visible") is not False,
            # Opt-in, default false: only an explicit true suppresses the
            # anchor mid-scene (see _assemble_prompt/_write_prompt).
            "pre_reveal": _truthy_flag(s.get("pre_reveal")),
            "dialogue": shot_dialogues[i],
        } for i, s in enumerate(shots)]
        return (None if errors else boards), errors, []

    boards, _errors, _notes = _ask(
        "ekonte", task, check, knowledge_dir, lessons_path, llm_tier, list_key="shots")
    return boards


# -- Sakuga: camera, axis, continuity -----------------------------------------

def _number(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) and not isinstance(value, bool) else None


def _to_shot(shot_id: str, scene: dict, board: dict, camera: dict) -> dict:
    """Merge one storyboard entry with its camera decisions into a ShotSpec.
    Values are normalised to the types shot_spec's validators expect.

    G-1253: is_avant and environment_lock are stamped here from the scene
    itself -- deterministically, in Python -- not left to a per-shot LLM
    call to get right every time. This is what actually prevents the live
    bug (environment_lock drifting away from the scene's real location),
    not just a check that reports it afterwards."""
    axis = camera.get("screen_axis")
    axis = axis if isinstance(axis, dict) else {}
    return {
        "shot_id": shot_id,
        "scene_id": scene["scene_id"],
        "is_avant": scene.get("is_avant", False),
        "environment_lock": scene.get("location", ""),
        "duration_sec": _number(camera.get("duration_sec")),
        "render_tier": _text(camera.get("render_tier")).upper(),
        "continuity_mode": _text(camera.get("continuity_mode")).upper(),
        # G-1254 director review: shot_role existed in shot_spec.py's Anti-
        # Monotony Gate (check_pacing_rhythm) and validators, but nothing
        # here ever asked the model for it or stamped it onto a shot -- so
        # every real shot silently defaulted to PRIMARY_ACTION forever, and
        # the gate could never be satisfied by an actual generated episode.
        "shot_role": _text(camera.get("shot_role")).upper() or "PRIMARY_ACTION",
        # G-1254: color designation (grounded in the real 色指定 role) --
        # a finite condition layered on the locked Settei base palette.
        # "normal" needs nothing else; shot_spec.validate_shot_spec()
        # requires color_delta + story_trigger for anything else.
        "condition": _text(camera.get("condition")).lower() or "normal",
        "color_delta": _text(camera.get("color_delta")),
        "story_trigger": _text(camera.get("story_trigger")),
        "screen_axis": {k: _text(axis.get(k)).lower() for k in ("subject_side", "facing_direction")},
        "axis_reset_neutral_shot": camera.get("axis_reset_neutral_shot") is True,
        "camera": {k: _text(camera.get(k)) for k in ("shot_size", "lens", "movement", "lighting")},
        **board,
    }


def _axis_text(shot: dict) -> str:
    axis = shot["screen_axis"]
    return f"{axis['subject_side']} side facing {axis['facing_direction']}"


def _check_camera(shot: dict, prev: dict | None) -> tuple[list[str], list[str]]:
    errors = shot_spec.validate_shot_spec(shot)
    notes = []
    errors += [f"camera '{k}' must be specific text" for k in ("lens", "movement", "lighting")
               if not _is_filled(shot["camera"][k])]
    size = shot["camera"]["shot_size"] = shot["camera"]["shot_size"].upper().replace(" ", "_").replace("-", "_")
    if size not in SHOT_SIZES:
        errors.append(f"shot_size '{size}' is not one of {', '.join(SHOT_SIZES)}")

    duration = shot["duration_sec"]
    if duration and duration > 0 and not MIN_SHOT_SEC <= duration <= MAX_SHOT_SEC:
        notes.append(f"duration_sec {duration:g} is outside {MIN_SHOT_SEC:g}-{MAX_SHOT_SEC:g} s for a single action")

    # doc 04:87-89: INSERT_MACRO/PILLOW_ENV shots up to 2.0s default to the
    # free PARALLAX_FREE tier -- shot_spec.default_render_tier() existed but
    # was never called anywhere (Muse review, 2026-12-26). A note, not an
    # override: the model may have picked the paid tier for a real reason
    # the Frozen-Photo verb scan would also catch, so only flag it when the
    # action genuinely has no motion verb either.
    if (shot["render_tier"] != "PARALLAX_FREE"
            and shot_spec.default_render_tier(shot["shot_role"], duration or 0) == "PARALLAX_FREE"
            and not shot_spec.find_frozen_photo_violation(shot.get("action") or "")):
        notes.append(f"this {shot['shot_role']} shot ({duration:g}s) could use the free PARALLAX_FREE tier "
                     f"instead of {shot['render_tier']}")

    mode = shot["continuity_mode"]
    if prev is None:
        if mode in ("FRAME_CHAIN_FROM_PREVIOUS", "MATCH_ON_ACTION"):
            errors.append(f"continuity_mode {mode} needs a previous shot, but there is none; use NEW_SCENE")
        return errors, notes

    # A previous shot that is itself broken has no axis worth comparing with.
    if not shot_spec.validate_shot_spec(prev):
        errors += shot_spec.check_axis_continuity(prev, shot)
        # check_axis_continuity only covers frame chains, but doc 05 carries
        # the facing direction across match-on-action cuts too.
        if (mode == "MATCH_ON_ACTION" and not shot["axis_reset_neutral_shot"]
                and prev["screen_axis"] != shot["screen_axis"]):
            notes.append(f"screen axis flips across a match-on-action cut: {_axis_text(prev)} -> {_axis_text(shot)}")
    if mode == "FRAME_CHAIN_FROM_PREVIOUS":
        prev_size = prev.get("camera", {}).get("shot_size")
        if prev_size and prev_size != size:
            notes.append(f"a frame chain starts on the previous shot's last frame, but the shot size changes "
                         f"({prev_size} -> {size})")
        if prev.get("scene_id") != shot["scene_id"]:
            notes.append("frame chain from the previous scene: only right if the camera never cuts between them")
    if mode == "MATCH_ON_ACTION" and prev.get("camera", {}).get("shot_size") == size:
        notes.append(f"same shot size ({size}) as the previous shot reads as a jump cut")
    return errors, notes


def _direct_camera(scene: dict, shot_id: str, board: dict, visual_anchor: str, prev_shot: dict | None,
                   knowledge_dir: str, lessons_path: str, llm_tier: str,
                   avant_excluded_colors: "frozenset[str] | set[str]" = frozenset()) -> dict:
    # One shot per call on purpose: asked for a list, qwen2.5-coder:14b nested
    # it differently in every trial run and lost whole scenes that way.
    if prev_shot:
        # Not its lighting: that gets copied into the new location.
        previous = (f"{prev_shot.get('camera', {}).get('shot_size')}, screen axis {prev_shot.get('screen_axis')}, "
                    f"{'same scene' if prev_shot.get('scene_id') == scene['scene_id'] else 'previous scene'}. "
                    f"It ended on: {prev_shot.get('end_frame')}")
    else:
        previous = "none, so continuity_mode must be NEW_SCENE"
    exclude = avant_excluded_colors if (scene.get("is_avant") or board.get("pre_reveal")) else frozenset()
    task = f"""Decide how this one shot is filmed. Do not change what happens in it.

SCENE: {scene.get('title', '')} -- {scene.get('location', '')}
PURPOSE: {scene.get('purpose', '')}
VISUAL ANCHOR (fixed look and palette): {visual_anchor}

PREVIOUS SHOT: {previous}

THIS SHOT
Action: {board['action']}
Starts on: {board['start_frame']}
Ends on: {board['end_frame']}

Return one flat object with exactly these keys:
{{
  "duration_sec": "2 to 5, a real number picked for THIS shot's own pacing need -- never reuse the same value for every shot in a scene",
  "render_tier": "one of the values below",
  "continuity_mode": "one of the values below",
  "shot_role": "one of the values below",
  "condition": "normal, unless the scene itself demands otherwise",
  "color_delta": "",
  "story_trigger": "",
  "screen_axis": {{"subject_side": "left", "facing_direction": "right"}},
  "axis_reset_neutral_shot": false,
  "shot_size": "one of the values below",
  "lens": "focal length and depth of field",
  "movement": "one camera move",
  "lighting": "key light direction and source"
}}
Allowed values (write only the value itself):
- duration_sec: {MIN_SHOT_SEC:g} to {MAX_SHOT_SEC:g}.
- render_tier: HIGGSFIELD_SAKUGA_1080P = bodies or objects really move (running, striking, breaking, exploding), costs
  credits. PARALLAX_FREE = calm shot where a still image with a camera move is enough, free.
- continuity_mode: NEW_SCENE = new place, time or subject. FRAME_CHAIN_FROM_PREVIOUS = the same camera continues
  without a cut, starting on the previous shot's last frame, so the shot size stays the same. MATCH_ON_ACTION = cut
  to a new angle on the same subject in the middle of the same action.
- shot_role: PRIMARY_ACTION = carries the scene's main action. INSERT_MACRO = a short close-up sensory detail
  (an object, hands, a texture). PILLOW_ENV = a short empty/atmosphere beat with no acting subject. REACTION_HOLD =
  a short held reaction, no new action. SYMBOLIC_MATCH_CUT = a short visual match between two unlike things. Use a
  non-PRIMARY_ACTION role for at least one shot in every 3-4 PRIMARY_ACTION shots in a row, or the cut reads flat.
- condition: leave "normal" unless the scene text itself clearly calls for one of night, dusk, backlit, flashback,
  emotional_high, danger. Only when NOT "normal": fill color_delta with one short explicit shift (e.g. "-15%
  saturation, cooler blue rim light") and story_trigger with the one beat that causes it. Do not invent a condition
  the scene text does not support.
- subject_side, facing_direction: left or right.
- shot_size: {', '.join(SHOT_SIZES)}.
Lighting must be possible at this location. {_palette_rule(visual_anchor, exclude=exclude)}
Keep screen_axis the same as the previous shot unless this is NEW_SCENE. Change the shot size on a cut to a new angle.
Set axis_reset_neutral_shot to true only for a deliberate neutral shot on the axis itself."""

    def check(data):
        shot = _to_shot(shot_id, scene, board, data)
        shot["errors"], shot["warnings"] = _check_camera(shot, prev_shot)
        return shot, shot["errors"], shot["warnings"]

    try:
        shot, _errors, _notes = _ask("sakuga", task, check, knowledge_dir, lessons_path, llm_tier)
    except LLMOutputError as e:
        shot = _to_shot(shot_id, scene, board, {})
        shot["errors"], shot["warnings"] = [str(e)], []
    if shot["axis_reset_neutral_shot"]:
        shot["warnings"].append("marked as a deliberate axis reset -- confirm it really is a neutral shot")
    return shot


# -- Video prompt: shot -> seven slots ----------------------------------------

# doc 05:27-34: for a project using a glow-style Higgsfield model, a model's
# own prose can quietly drop the one line that stops a non-wizard character
# from reading as having a magic body aura. anti_aura_lock (opt-in, see
# _assemble_prompt) stamps it in Python instead of trusting the LLM to keep
# it under 60-80-word pressure (Muse review, 2026-12-26: confirmed this never
# appeared in any generated prompt despite being "mandatory" in the doc).
ANTI_AURA_SENTENCE = ("localized emissive glow strictly confined to the named light source "
                      "(screen/flame) only; matte non-glowing skin, hair and clothing; no "
                      "character body aura, no glowing hair.")


def _anchor_without_reveal(visual_anchor: str, exclude_colors: "frozenset[str] | set[str]") -> str:
    """A pre_reveal shot is the SAME character, in the SAME place, just
    before gaining one later detail (a gauntlet, a glow) -- unlike is_avant
    (a genuinely different person/world), dropping the WHOLE anchor loses
    base identity (age, build, coat) that is true in every shot of the
    story. Only the sentence(s) naming an excluded (reveal-only) color are
    stripped; everything else in the anchor survives. With no colors
    configured, there's no way to tell which part is reveal-only, so this
    falls back to the old, safe behavior of suppressing the anchor
    entirely (empty string) rather than guessing."""
    if not exclude_colors:
        return ""
    excluded_lower = {c.lower() for c in exclude_colors}
    # Muse post-sync review, P1, 2026-12-27: a real project anchor is often
    # written as ONE long comma-separated sentence, so splitting on
    # sentence-enders alone treats the whole anchor as "the sentence" that
    # names the reveal color and wipes out identity (age/build/clothes)
    # along with it. Split at clause boundaries too -- only the clause
    # naming the reveal color is lost, not the whole anchor.
    sentences = re.split(r"(?<=[.!?,;])\s+|\s+--\s+", visual_anchor.strip())
    kept = [s for s in sentences if not any(c in s.lower() for c in excluded_lower)]
    return " ".join(kept).strip()


def _assemble_prompt(shot: dict, slots: dict, visual_anchor: str, anti_aura_lock: bool = False,
                      exclude_colors: "frozenset[str] | set[str]" = frozenset()) -> str:
    """Slot text comes from the LLM; axis, anchor and environment_lock are
    inserted here so they cannot be paraphrased. An unfilled slot is left
    out entirely, which is what makes validate_7slot_prompt() report it.

    G-1253: environment_lock is never taken from the LLM's own answer --
    it is stamped from shot["environment_lock"] (set deterministically from
    the scene's own location in _to_shot()), since a per-shot LLM call
    drifting [ENVIRONMENT LOCK] away from the scene's real physical place
    was the live bug this closes.

    anti_aura_lock: see ANTI_AURA_SENTENCE. Only applies where the anchor
    character is actually in frame (anchor_subject_visible and not
    is_avant) -- an avant/no-anchor shot has no "non-wizard character" for
    the sentence to protect."""
    lines = []
    for key, header in SLOT_KEYS.items():
        if key == "environment_lock" and shot.get("environment_lock"):
            text = shot["environment_lock"]
        else:
            # Models often repeat the header inside the value.
            text = _text(slots.get(key)).removeprefix(header).strip()
        if not _is_filled(text):
            continue
        if (key == "lighting_palette" and anti_aura_lock and shot["anchor_subject_visible"]
                and not (shot.get("is_avant") or shot.get("pre_reveal"))):
            text = text.rstrip()
            if text and text[-1] not in ".!?":
                text += "."
            text += f" {ANTI_AURA_SENTENCE}"
        if key == "subject":
            axis = shot["screen_axis"]
            text = f"Subject on screen {axis['subject_side']}, facing {axis['facing_direction']}. {text}"
            # G-1247 doc 01: an avant (pre-reveal) shot must never contain the
            # Visual Anchor -- it describes the character AFTER the story's
            # transition. This overrides anchor_subject_visible, an LLM-set
            # flag that defaults to True and can't be trusted alone (Muse
            # review, 2026-12-26: one omitted "false" leaked the anchor,
            # hex codes included, into a pre-reveal prompt).
            if shot["anchor_subject_visible"] and not shot.get("is_avant"):
                # pre_reveal keeps base identity, stripping only the
                # reveal-specific sentence(s) -- see _anchor_without_reveal.
                anchor_text = (_anchor_without_reveal(visual_anchor, exclude_colors)
                               if shot.get("pre_reveal") else visual_anchor.strip())
                if anchor_text:
                    # G-1254 director review: a bare space here read as
                    # run-on prose whenever the model's action text had no
                    # trailing punctuation (e.g. "...on hand and keyboard
                    # Kai: thin, grim-faced..."). Force a sentence
                    # boundary instead.
                    text = text.rstrip()
                    if text and text[-1] not in ".!?":
                        text += "."
                    text += f" {anchor_text}"
        lines.append(f"{header} {text}")
    # Muse comparative review, D1, 2026-12-27: dialogue was assigned to a
    # shot in _storyboard but never reached the VideoPrompt stage at all --
    # no generated shot ever knew a line was being spoken in it. Stamped
    # deterministically (not left to the LLM): the mouth moves in sync
    # with the words, no voice is generated, the real voice is recorded
    # over it afterward (silent_mouth_postdub).
    for d in shot.get("dialogue") or []:
        lines.append(f'[DIALOGUE] {d["speaker"]} mouths these words, lips moving in sync, '
                      f'no voice generated (silent, post-dub later): "{d["line"]}"')
    # PIPELINE-AUDIT-ZA-CLAUDE-2027-01-02.md, P0 #15: monologue.py already
    # models inner-voice lines as a separate channel from dialogue
    # (KNJIGA-GLASOV.md: adult Axonris's inner monologue keeps the mouth
    # still), but nothing ever rendered shot["monologue"] into the prompt --
    # same "stamped deterministically" wiring as dialogue got from Muse D1.
    for m in shot.get("monologue") or []:
        lines.append(f'[MONOLOGUE] {m["speaker"]} thinks these words, mouth still, '
                      f'no voice generated (silent, post-dub later): "{m["line"]}"')
    return "\n".join(lines)


def _write_prompt(scene: dict, shot: dict, visual_anchor: str, knowledge_dir: str, lessons_path: str,
                  llm_tier: str, avant_excluded_colors: frozenset[str] | set[str] = frozenset(),
                  anti_aura_lock: bool = False) -> None:
    """Fill shot['prompt'] and add any remaining prompt problems to the shot.

    avant_excluded_colors only applies to a shot with is_avant or pre_reveal
    True (a shot before the story's power/equipment exists yet) -- it never
    restricts a shot after the reveal, and is empty by default for any
    story that has no such split. anti_aura_lock: see
    _assemble_prompt/ANTI_AURA_SENTENCE."""
    exclude = avant_excluded_colors if (shot.get("is_avant") or shot.get("pre_reveal")) else frozenset()
    brief = {k: shot[k] for k in ("duration_sec", "continuity_mode", "screen_axis", "camera", "action",
                                  "start_frame", "end_frame", "anchor_subject_visible", "condition",
                                  "color_delta", "shot_role", "render_tier", "is_avant", "pre_reveal")}
    task = f"""Write the video prompt for this one shot, as seven slots.

SHOT:
{json.dumps(brief, ensure_ascii=False, indent=2)}

LOCATION: {scene.get('location', '')}
SCENE: {scene.get('scenario', '')}

VISUAL ANCHOR (added to the prompt automatically -- do NOT describe the character's look yourself):
{visual_anchor}

Return:
{{
  "camera_lens": "one phrase with the angle, shot size, lens and camera move of this shot",
  "subject": "pose and framing only; screen side and facing direction are added automatically",
  "single_action": "the one action, from start frame to end frame",
  "secondary_physics": "what moves as a result: cloth, hair, dust, sparks",
  "lighting_palette": "key light direction and colors",
  "environment_lock": "the fixed background of this location",
  "stability": "consistent proportions, clean linework, single continuous shot, no text, no subtitles, no UI"
}}
All seven together: 60-80 words. Concrete physical description only, no poetic language. Do not repeat slot names in the text.
{_palette_rule(visual_anchor, exclude=exclude)}"""

    excluded_lower = {c.lower() for c in exclude}
    allowed_hex = {h.lower() for h in _HEX_RE.findall(visual_anchor)} - excluded_lower

    def check(data):
        prompt = _assemble_prompt(shot, data, visual_anchor, anti_aura_lock=anti_aura_lock,
                                   exclude_colors=exclude)
        errors = shot_spec.validate_7slot_prompt(prompt)
        notes = []
        written = " ".join(_text(data.get(k)) for k in SLOT_KEYS)
        words = len(written.split())
        if not MIN_PROMPT_WORDS <= words <= MAX_PROMPT_WORDS:
            notes.append(f"the seven slots have {words} words together; aim for 60-80")
        foreign = sorted({h for h in _HEX_RE.findall(written) if h.lower() not in allowed_hex})
        if foreign:
            notes.append(f"colors not in the Visual Anchor: {', '.join(foreign)}")
        return prompt, errors, notes

    prompt, errors, notes = _ask("video_prompt", task, check, knowledge_dir, lessons_path, llm_tier)
    shot["prompt"] = prompt
    shot["errors"] += errors
    shot["warnings"] += notes


# -- Public entry points ------------------------------------------------------

def generate_shots_for_scene(scene: dict, visual_anchor: str, prev_shot: dict | None, knowledge_dir: str,
                             lessons_path: str, llm_tier: str = "tier_1",
                             avant_excluded_colors: frozenset[str] | set[str] = frozenset(),
                             anti_aura_lock: bool = False) -> list[dict]:
    """One written scene -> 1-3 ShotSpec dicts with finished prompts.

    Each shot carries 'valid', 'errors' (validator failures left after the
    retry) and 'warnings' (house-style misses for a human to judge). Raises
    LLMOutputError only when the scene could not be broken into shots at all.
    avant_excluded_colors, anti_aura_lock: see _write_prompt.
    """
    boards = _storyboard(scene, visual_anchor, knowledge_dir, lessons_path, llm_tier)
    shots = []
    for i, board in enumerate(boards, 1):
        shot = _direct_camera(scene, f"{scene['scene_id']}_sh{i:02d}", board, visual_anchor, prev_shot,
                              knowledge_dir, lessons_path, llm_tier,
                              avant_excluded_colors=avant_excluded_colors)
        shot["prompt"] = ""
        if shot["errors"]:
            # The prompt is derived from these values; writing one from a
            # broken spec would only hide the problem.
            shot["errors"].append("prompt not written: fix the shot spec first")
        else:
            try:
                _write_prompt(scene, shot, visual_anchor, knowledge_dir, lessons_path, llm_tier,
                              avant_excluded_colors=avant_excluded_colors, anti_aura_lock=anti_aura_lock)
            except LLMOutputError as e:
                shot["errors"].append(str(e))
        shot["valid"] = not shot["errors"]
        shots.append(shot)
        prev_shot = shot
    return shots


def generate_full_episode(premise: str, visual_anchor: str, num_scenes: int, knowledge_dir: str,
                          lessons_path: str, llm_tier: str = "tier_1",
                          avant_excluded_colors: frozenset[str] | set[str] = frozenset(),
                          anti_aura_lock: bool = False) -> dict:
    """Write a whole episode and pre-flight it.

    A malformed Visual Anchor raises before any LLM call, since it ends up in
    every prompt. If one scene fails, it is recorded in 'scene_errors' and the
    rest of the episode is still written. Only 'ready_to_generate' answers "may
    credits be spent?": preflight alone does not look at prompts or at scenes
    that produced no shots.

    avant_excluded_colors: hex codes (from visual_anchor) that must not be
    used in any shot whose scene has is_avant=True -- a signature color for
    a power/state that doesn't exist yet at that point in the story. Empty
    by default; a story with no avant/reveal split is unaffected.
    anti_aura_lock: see _assemble_prompt/ANTI_AURA_SENTENCE. Off by default.
    """
    anchor_errors = settei.validate_visual_anchor_string(visual_anchor)
    if anchor_errors:
        raise ValueError(f"Visual Anchor needs fixing by its author: {'; '.join(anchor_errors)}")

    scenes = generate_scene_breakdown(premise, visual_anchor, num_scenes, knowledge_dir, lessons_path, llm_tier)
    shots: list[dict] = []
    scene_errors: dict[str, str] = {}
    prev_shot = None
    for scene in scenes:
        try:
            new_shots = generate_shots_for_scene(
                scene, visual_anchor, prev_shot, knowledge_dir, lessons_path, llm_tier,
                avant_excluded_colors=avant_excluded_colors, anti_aura_lock=anti_aura_lock)
        except LLMOutputError as e:
            scene_errors[scene["scene_id"]] = str(e)
            prev_shot = None  # nothing to chain from across the gap
            continue
        shots += new_shots
        prev_shot = new_shots[-1]

    preflight = pipeline.preflight_check_shot_list(visual_anchor, shots, premise, scenes=scenes)
    return {
        "premise": premise,
        "visual_anchor": visual_anchor,
        "scenes": scenes,
        "shots": shots,
        "scene_errors": scene_errors,
        "preflight": preflight,
        "ready_to_generate": (
            bool(shots) and preflight["ok"] and not scene_errors and all(s["valid"] for s in shots)
            and not preflight["pacing_warnings"]
        ),
        "providers_used": [llm_client.get_model()],
        "world_physics_doc_used": os.path.isfile(os.path.join(knowledge_dir, persona_prompt.WORLD_PHYSICS_DOC)),
    }
