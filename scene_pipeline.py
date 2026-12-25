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


def _palette_rule(visual_anchor: str) -> str:
    colors = list(dict.fromkeys(_HEX_RE.findall(visual_anchor)))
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
    task = f"""Write the scenario for an episode of exactly {num_scenes} scene(s).

PREMISE (written by the author -- this is canon):
{premise}

VISUAL ANCHOR (approved look -- never change or contradict it):
{visual_anchor}

Dramatize only what the premise supports. Do not invent named characters, world rules or backstory; if the
story needs a decision the premise does not make, put it in "open_questions" for the author instead.
Cover the premise's events in order, keeping each cause and effect as the author wrote it.
Each scene has exactly one dramatic function: Ki, Sho, Ten or Ketsu. {ten_rule}Later scenes must follow from earlier ones.

Return:
{{"scenes": [{{
  "title": "short title",
  "function": "Ki",
  "purpose": "the one emotional or story change this scene causes",
  "location": "where, and time of day",
  "scenario": "the written scene",
  "dialogue": [{{"speaker": "name", "line": "spoken line"}}],
  "open_questions": ["question for the author"]
}}]}}
"scenario" is the full written scene, not a summary: 80-150 words, present tense, beat by beat, only what is seen
and heard. "dialogue" and "open_questions" may be empty lists."""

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
                "scenario": _text(scene.get("scenario")),
                "dialogue": dialogue,
                "open_questions": [q for q in questions if _text(q)] if isinstance(questions, list) else [],
                "warnings": warnings,
            })
        if num_scenes > 1 and not any(s["function"] == "Ten" for s in result):
            errors.append("no scene has the function Ten (the unexpected turn)")
        # A half-right breakdown is not something to build shots on.
        return (None if errors else result), errors, notes

    scenes, _errors, _notes = _ask(
        "showrunner", task, check, knowledge_dir, lessons_path, llm_tier, list_key="scenes")
    return scenes


# -- E-konte: scene -> shots --------------------------------------------------

def _storyboard(scene: dict, visual_anchor: str, knowledge_dir: str, lessons_path: str, llm_tier: str) -> list[dict]:
    task = f"""Break this scene into 1 to {MAX_SHOTS_PER_SCENE} shots, in screen order.

SCENE:
{json.dumps({k: v for k, v in scene.items() if k not in ("warnings", "open_questions")}, ensure_ascii=False, indent=2)}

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
  "anchor_subject_visible": true
}}]}}
"anchor_subject_visible" is false only when nothing described in the Visual Anchor is in the shot."""

    def check(data):
        shots = _object_list(data, "shots")
        if shots is None:
            return None, ["'shots' must be a non-empty list of objects"], []
        errors = []
        if len(shots) > MAX_SHOTS_PER_SCENE:
            errors.append(f"at most {MAX_SHOTS_PER_SCENE} shots per scene, got {len(shots)}")
        for i, shot in enumerate(shots, 1):
            errors += _missing(shot, ("action", "start_frame", "end_frame"), f"shot {i}")
            if _is_filled(shot.get("start_frame")) and _text(shot["start_frame"]) == _text(shot.get("end_frame")):
                errors.append(f"shot {i}: start_frame and end_frame are identical, so there is no movement")
        boards = [{
            "action": _text(s.get("action")),
            "start_frame": _text(s.get("start_frame")),
            "end_frame": _text(s.get("end_frame")),
            # Anything but an explicit false keeps the anchor in the prompt.
            "anchor_subject_visible": s.get("anchor_subject_visible") is not False,
        } for s in shots]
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


def _to_shot(shot_id: str, scene_id: str, board: dict, camera: dict) -> dict:
    """Merge one storyboard entry with its camera decisions into a ShotSpec.
    Values are normalised to the types shot_spec's validators expect."""
    axis = camera.get("screen_axis")
    axis = axis if isinstance(axis, dict) else {}
    return {
        "shot_id": shot_id,
        "scene_id": scene_id,
        "duration_sec": _number(camera.get("duration_sec")),
        "render_tier": _text(camera.get("render_tier")).upper(),
        "continuity_mode": _text(camera.get("continuity_mode")).upper(),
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
                   knowledge_dir: str, lessons_path: str, llm_tier: str) -> dict:
    # One shot per call on purpose: asked for a list, qwen2.5-coder:14b nested
    # it differently in every trial run and lost whole scenes that way.
    if prev_shot:
        # Not its lighting: that gets copied into the new location.
        previous = (f"{prev_shot.get('camera', {}).get('shot_size')}, screen axis {prev_shot.get('screen_axis')}, "
                    f"{'same scene' if prev_shot.get('scene_id') == scene['scene_id'] else 'previous scene'}. "
                    f"It ended on: {prev_shot.get('end_frame')}")
    else:
        previous = "none, so continuity_mode must be NEW_SCENE"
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
  "duration_sec": 4.0,
  "render_tier": "one of the values below",
  "continuity_mode": "one of the values below",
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
- subject_side, facing_direction: left or right.
- shot_size: {', '.join(SHOT_SIZES)}.
Lighting must be possible at this location. {_palette_rule(visual_anchor)}
Keep screen_axis the same as the previous shot unless this is NEW_SCENE. Change the shot size on a cut to a new angle.
Set axis_reset_neutral_shot to true only for a deliberate neutral shot on the axis itself."""

    def check(data):
        shot = _to_shot(shot_id, scene["scene_id"], board, data)
        shot["errors"], shot["warnings"] = _check_camera(shot, prev_shot)
        return shot, shot["errors"], shot["warnings"]

    try:
        shot, _errors, _notes = _ask("sakuga", task, check, knowledge_dir, lessons_path, llm_tier)
    except LLMOutputError as e:
        shot = _to_shot(shot_id, scene["scene_id"], board, {})
        shot["errors"], shot["warnings"] = [str(e)], []
    if shot["axis_reset_neutral_shot"]:
        shot["warnings"].append("marked as a deliberate axis reset -- confirm it really is a neutral shot")
    return shot


# -- Video prompt: shot -> seven slots ----------------------------------------

def _assemble_prompt(shot: dict, slots: dict, visual_anchor: str) -> str:
    """Slot text comes from the LLM; axis and anchor are inserted here so they
    cannot be paraphrased. An unfilled slot is left out entirely, which is what
    makes validate_7slot_prompt() report it."""
    lines = []
    for key, header in SLOT_KEYS.items():
        # Models often repeat the header inside the value.
        text = _text(slots.get(key)).removeprefix(header).strip()
        if not _is_filled(text):
            continue
        if key == "subject":
            axis = shot["screen_axis"]
            text = f"Subject on screen {axis['subject_side']}, facing {axis['facing_direction']}. {text}"
            if shot["anchor_subject_visible"]:
                text += f" {visual_anchor.strip()}"
        lines.append(f"{header} {text}")
    return "\n".join(lines)


def _write_prompt(scene: dict, shot: dict, visual_anchor: str, knowledge_dir: str, lessons_path: str,
                  llm_tier: str) -> None:
    """Fill shot['prompt'] and add any remaining prompt problems to the shot."""
    brief = {k: shot[k] for k in ("duration_sec", "continuity_mode", "screen_axis", "camera", "action",
                                  "start_frame", "end_frame", "anchor_subject_visible")}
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
{_palette_rule(visual_anchor)}"""

    allowed_hex = {h.lower() for h in _HEX_RE.findall(visual_anchor)}

    def check(data):
        prompt = _assemble_prompt(shot, data, visual_anchor)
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
                             lessons_path: str, llm_tier: str = "tier_1") -> list[dict]:
    """One written scene -> 1-3 ShotSpec dicts with finished prompts.

    Each shot carries 'valid', 'errors' (validator failures left after the
    retry) and 'warnings' (house-style misses for a human to judge). Raises
    LLMOutputError only when the scene could not be broken into shots at all.
    """
    boards = _storyboard(scene, visual_anchor, knowledge_dir, lessons_path, llm_tier)
    shots = []
    for i, board in enumerate(boards, 1):
        shot = _direct_camera(scene, f"{scene['scene_id']}_sh{i:02d}", board, visual_anchor, prev_shot,
                              knowledge_dir, lessons_path, llm_tier)
        shot["prompt"] = ""
        if shot["errors"]:
            # The prompt is derived from these values; writing one from a
            # broken spec would only hide the problem.
            shot["errors"].append("prompt not written: fix the shot spec first")
        else:
            try:
                _write_prompt(scene, shot, visual_anchor, knowledge_dir, lessons_path, llm_tier)
            except LLMOutputError as e:
                shot["errors"].append(str(e))
        shot["valid"] = not shot["errors"]
        shots.append(shot)
        prev_shot = shot
    return shots


def generate_full_episode(premise: str, visual_anchor: str, num_scenes: int, knowledge_dir: str,
                          lessons_path: str, llm_tier: str = "tier_1") -> dict:
    """Write a whole episode and pre-flight it.

    A malformed Visual Anchor raises before any LLM call, since it ends up in
    every prompt. If one scene fails, it is recorded in 'scene_errors' and the
    rest of the episode is still written. Only 'ready_to_generate' answers "may
    credits be spent?": preflight alone does not look at prompts or at scenes
    that produced no shots.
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
                scene, visual_anchor, prev_shot, knowledge_dir, lessons_path, llm_tier)
        except LLMOutputError as e:
            scene_errors[scene["scene_id"]] = str(e)
            prev_shot = None  # nothing to chain from across the gap
            continue
        shots += new_shots
        prev_shot = new_shots[-1]

    preflight = pipeline.preflight_check_shot_list(visual_anchor, shots)
    return {
        "premise": premise,
        "visual_anchor": visual_anchor,
        "scenes": scenes,
        "shots": shots,
        "scene_errors": scene_errors,
        "preflight": preflight,
        "ready_to_generate": bool(shots) and preflight["ok"] and not scene_errors and all(s["valid"] for s in shots),
    }
