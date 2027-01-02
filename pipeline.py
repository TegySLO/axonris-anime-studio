# pipeline.py -- Phase 5 of G-1247: one pre-flight check over a full shot
# list (settei Visual Anchor + every ShotSpec) before any generation call
# is made, so a malformed shot is caught for $0, not after spending real
# Higgsfield credits (Blaz: "samo 100 creditsov, zelo malo").
import re

import character_voice_assignment
import minor_safety_check
import pre_generation_gate
import reference_pack
import settei
import shot_spec

# G-1253: regex for a reincarnation/death-then-wakes-up transition in a
# premise (SL + EN) -- when it matches, the episode must split into a
# separate pre-transition "avant" scene and a post-transition scene, each
# with its own physical [ENVIRONMENT LOCK].
_AVANT_TRANSITION_RE = re.compile(
    r"\b(dies?\b.*?\bwakes?\s+up|umre\b.*?\bprebudi|reincarnat\w*|reborn|transmigrat\w*)\b",
    re.IGNORECASE | re.DOTALL,
)


def requires_avant_scene(premise_text: str) -> bool:
    return bool(_AVANT_TRANSITION_RE.search(premise_text or ""))


def check_avant_split(premise_text: str, shots: list[dict]) -> list[str]:
    if not requires_avant_scene(premise_text):
        return []

    errors = []
    avant_shots = [s for s in shots if s.get("is_avant")]
    post_shots = [s for s in shots if not s.get("is_avant")]

    if not avant_shots:
        errors.append(
            "premise describes a death/reincarnation transition but no shot has is_avant=True "
            "(missing a separate Scene 0 / sc00_avant for the pre-transition world)"
        )
    if not post_shots:
        errors.append(
            "premise describes a death/reincarnation transition but every shot has is_avant=True "
            "(missing the post-transition scene)"
        )
    if avant_shots and post_shots:
        avant_envs = {shot_spec.extract_environment_lock(s) for s in avant_shots}
        post_envs = {shot_spec.extract_environment_lock(s) for s in post_shots}
        shared = avant_envs & post_envs
        if shared:
            errors.append(
                "AVANT (pre-transition) and post-transition shots share an identical "
                f"[ENVIRONMENT LOCK] ({sorted(shared)}) -- they must be two different physical worlds"
            )
    return errors


def preflight_check_shot_list(
    visual_anchor: str, shots: list[dict], premise: str = "", world_rules_path: str = "",
    scenes: list[dict] | None = None, project_profile: dict | None = None,
) -> dict:
    anchor_errors = settei.validate_visual_anchor_string(visual_anchor)

    shot_errors: dict[str, list[str]] = {}
    for i, shot in enumerate(shots):
        shot_id = shot.get("shot_id") or "<missing shot_id>"
        errors = list(shot_spec.validate_shot_spec(shot))

        # G-1248 finding: these two were already written but never
        # actually wired into the preflight check.
        # G-1253 finding: "prompt" is the real key scene_pipeline.py's
        # _write_prompt() writes to -- "compiled_7slot_motion_prompt" never
        # existed on a real shot, so this check never actually ran in
        # production, only against test fixtures that matched the wrong name.
        prompt = shot.get("prompt")
        if prompt:
            errors.extend(shot_spec.validate_7slot_prompt(prompt))
            if "EDITING." in prompt or "REFERENCE SHEET." in prompt:
                errors.extend(shot_spec.validate_director_prompt(prompt))
        if i > 0:
            errors.extend(shot_spec.check_axis_continuity(shots[i - 1], shot))
        errors.extend(shot_spec.check_era_environment_coherence(shot))
        if world_rules_path and prompt:
            errors.extend(shot_spec.check_prompt_against_world_rules(prompt, world_rules_path))

        if errors:
            shot_errors[shot_id] = errors

    avant_errors = check_avant_split(premise, shots) if premise else []

    scene_errors: list[str] = []
    tts_generated_scene_ids = set()
    for scene in (scenes or []):
        scene_errors.extend(shot_spec.validate_scene_transition_type(scene))
        scene_errors.extend(shot_spec.validate_dialogue_mode(scene))
        if scene.get("dialogue_mode") == "tts_generated":
            tts_generated_scene_ids.add(scene.get("scene_id"))

    # Only a scene that opted into generated voice needs a real emotion
    # note per line -- silent_mouth_postdub is performed live by the user,
    # who needs no written delivery direction.
    for shot in shots:
        if shot.get("scene_id") in tts_generated_scene_ids:
            scene_errors.extend(character_voice_assignment.validate_emotion_present(shot.get("dialogue") or []))

    # GLOBOKA-ANALIZA-MANGA-MONOLOG-TEMPO-2027-01-01.md acceptance test 3:
    # every shot needs a position in the hierarchy and a reference_pack, or
    # is blocked. Advisory only for now -- Ekonte/Showrunner don't attach
    # episode_id/sequence_id/scene_id/beat_id/reference_pack yet, so a hard
    # gate today would reject every real shot in production, not just bad
    # ones. Reported so the gap stays visible instead of silently passing.
    hierarchy_reference_warnings = {
        shot.get("shot_id") or "<missing shot_id>": errs
        for shot in shots
        if (errs := reference_pack.validate_shot_ready_for_generation(shot))
    }

    # GENERIRANJE-OMEJITVE-ORODIJ-2027-01-01.md: check_shot_complexity
    # existed with no caller in the repo -- same island pattern as
    # mux_dialogue_audio before assemble_scene. Advisory only, same
    # reasoning as hierarchy_reference_warnings above.
    complexity_split_warnings = {
        shot.get("shot_id") or "<missing shot_id>": errs
        for shot in shots
        if (errs := reference_pack.check_shot_complexity(shot))
    }

    # UPDATE-KADRI-KOTI-2027-01-02.md (Yugi): check_block_shot_angles existed
    # but had no caller anywhere in the repo -- same island pattern as
    # check_shot_complexity above. Grouped by block_id; a shot with no
    # block_id is skipped (no upstream persona sets it on real shots yet,
    # same reasoning as hierarchy_reference_warnings above).
    shots_by_block: dict[str, list[dict]] = {}
    for shot in shots:
        block_id = shot.get("block_id")
        if block_id:
            shots_by_block.setdefault(block_id, []).append(shot)
    block_angle_warnings = {
        block_id: errs
        for block_id, block_shots in shots_by_block.items()
        if (errs := pre_generation_gate.check_block_shot_angles(block_shots))
    }

    result = {
        "ok": not anchor_errors and not shot_errors and not avant_errors and not scene_errors,
        "anchor_errors": anchor_errors,
        "shot_errors": shot_errors,
        "avant_errors": avant_errors,
        "scene_errors": scene_errors,
        "hierarchy_reference_warnings": hierarchy_reference_warnings,
        "complexity_split_warnings": complexity_split_warnings,
        "block_angle_warnings": block_angle_warnings,
        "pacing_warnings": (
            shot_spec.check_pacing_rhythm(shots)
            + shot_spec.check_uniform_shot_duration(shots)
            + shot_spec.check_minimum_cuts_for_climax(scenes or [], shots)
            + character_voice_assignment.check_shot_speaker_complexity(shots)
        ),
        "minor_safety_warnings": minor_safety_check.scan_shots_for_minor_safety_risk(shots)["flagged_shot_ids"],
    }

    # GLAS-IN-BARVA-NALOGA-2027-01-01.md "barvni validator". Optional --
    # no project_profile means no color check runs, so existing callers
    # (none of which pass one yet) are unaffected.
    if project_profile is not None:
        color_law_warnings = {
            shot.get("shot_id") or "<missing shot_id>": errs
            for shot in shots
            if (errs := pre_generation_gate.check_color_law(shot.get("prompt", ""), project_profile))
        }
        result["color_law_warnings"] = color_law_warnings

    return result
