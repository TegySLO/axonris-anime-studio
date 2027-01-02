# test_pipeline.py -- TDD for Phase 5 of G-1247: a single pre-flight check
# that validates a full shot list (settei anchor + every ShotSpec) before
# any generation call is made, so a bad shot is caught for $0, not after
# spending Higgsfield credits.
import unittest

import pipeline

_VALID_ANCHOR = (
    "Axonris: tall broad-shouldered forge-smith silhouette, close-cropped "
    "dark hair streaked with ash-grey, amber eyes with a faint ember glow "
    "at the pupil, wears a cracked obsidian chest-plate trimmed in #ff8a3d "
    "molten-orange piping over a deep #15100c under-robe, left gauntlet "
    "fused permanently to his forearm and etched with faint glowing runes "
    "that pulse in time with his heartbeat, a long scorched trailing coat "
    "hem that drags slightly behind him when he walks through the forge "
    "chamber at a measured, deliberate pace, never rushed, always watching."
)

_VALID_SHOT = {
    "shot_id": "S01",
    "duration_sec": 5,
    "render_tier": "HIGGSFIELD_SAKUGA_1080P",
    "continuity_mode": "NEW_SCENE",
    "screen_axis": {"subject_side": "left", "facing_direction": "right"},
}


class TestPreflightHierarchyAndReferencePackAdvisory(unittest.TestCase):
    """GLOBOKA-ANALIZA-MANGA-MONOLOG-TEMPO-2027-01-01.md acceptance test 3:
    every shot needs a hierarchy position and a reference_pack, or it is
    flagged. Advisory only for now (does not flip report["ok"]) -- Ekonte/
    Showrunner don't attach these fields yet, so making this a hard gate
    today would reject every real shot in production, not just bad ones.
    Reported separately so it is visible, not a silent no-op module."""

    def test_a_shot_missing_hierarchy_and_reference_pack_is_flagged(self):
        report = pipeline.preflight_check_shot_list(_VALID_ANCHOR, [_VALID_SHOT])
        self.assertIn("S01", report["hierarchy_reference_warnings"])
        self.assertTrue(report["ok"])  # advisory only -- does not block today's shots

    def test_a_fully_positioned_shot_with_a_reference_pack_has_no_warning(self):
        complete_shot = dict(
            _VALID_SHOT, episode_id="ep01", sequence_id="seq01", scene_id="sc01",
            beat_id="b01", reference_pack=[{"role": "character"}],
        )
        report = pipeline.preflight_check_shot_list(_VALID_ANCHOR, [complete_shot])
        self.assertNotIn("S01", report["hierarchy_reference_warnings"])


class TestPreflightComplexitySplitAdvisory(unittest.TestCase):
    """GENERIRANJE-OMEJITVE-ORODIJ-2027-01-01.md: reference_pack.check_shot_complexity
    existed but had no caller anywhere in the repo -- same island pattern as
    mux_dialogue_audio before assemble_scene. Advisory only, same reason as
    hierarchy_reference_warnings above."""

    def test_a_too_complex_shot_is_flagged_with_a_split_recommendation(self):
        complex_shot = dict(_VALID_SHOT, character_count=4, movement_speed="fast", layer_count=3)
        report = pipeline.preflight_check_shot_list(_VALID_ANCHOR, [complex_shot])
        self.assertIn("S01", report["complexity_split_warnings"])
        self.assertTrue(report["ok"])  # advisory only

    def test_a_simple_shot_has_no_complexity_warning(self):
        report = pipeline.preflight_check_shot_list(_VALID_ANCHOR, [_VALID_SHOT])
        self.assertNotIn("S01", report["complexity_split_warnings"])


class TestPreflightBlockAngleAdvisory(unittest.TestCase):
    """UPDATE-KADRI-KOTI-2027-01-02.md (Yugi): pre_generation_gate.check_block_shot_angles
    existed but had no caller anywhere in the repo -- same island pattern. Grouped by
    block_id; a shot with no block_id is skipped (no upstream persona sets it yet on
    real shots, same reasoning as hierarchy_reference_warnings above)."""

    def test_two_shots_in_the_same_block_with_the_same_angle_are_flagged(self):
        shot_a = dict(_VALID_SHOT, shot_id="S01", block_id="blk01", camera_angle="wide")
        shot_b = dict(_VALID_SHOT, shot_id="S02", block_id="blk01", camera_angle="wide")
        report = pipeline.preflight_check_shot_list(_VALID_ANCHOR, [shot_a, shot_b])
        self.assertIn("blk01", report["block_angle_warnings"])
        self.assertTrue(report["ok"])  # advisory only

    def test_a_shot_with_no_block_id_is_skipped(self):
        report = pipeline.preflight_check_shot_list(_VALID_ANCHOR, [_VALID_SHOT])
        self.assertEqual(report["block_angle_warnings"], {})

    def test_different_angles_in_the_same_block_have_no_warning(self):
        shot_a = dict(_VALID_SHOT, shot_id="S01", block_id="blk01", camera_angle="wide")
        shot_b = dict(_VALID_SHOT, shot_id="S02", block_id="blk01", camera_angle="close-up")
        report = pipeline.preflight_check_shot_list(_VALID_ANCHOR, [shot_a, shot_b])
        self.assertNotIn("blk01", report["block_angle_warnings"])


class TestPreflightColorLawAdvisory(unittest.TestCase):
    """GLAS-IN-BARVA-NALOGA-2027-01-01.md "barvni validator". pre_generation_gate.check_color_law
    already existed but was never called from the real preflight path -- same
    island pattern. Optional project_profile param keeps old callers (no
    project_profile) unaffected -- no color check runs without one."""

    def test_no_project_profile_given_runs_no_color_check(self):
        foreign_color_shot = dict(_VALID_SHOT, prompt="a figure in a #123456 robe")
        report = pipeline.preflight_check_shot_list(_VALID_ANCHOR, [foreign_color_shot])
        self.assertNotIn("color_law_warnings", report)

    def test_a_foreign_hex_color_in_the_prompt_is_flagged(self):
        foreign_color_shot = dict(_VALID_SHOT, prompt="a figure in a #123456 robe")
        project_profile = {"color_law": {"#ff8a3d": "ember", "#15100c": "under-robe"}}
        report = pipeline.preflight_check_shot_list(
            _VALID_ANCHOR, [foreign_color_shot], project_profile=project_profile
        )
        self.assertIn("S01", report["color_law_warnings"])

    def test_an_approved_color_in_the_prompt_has_no_warning(self):
        approved_color_shot = dict(_VALID_SHOT, prompt="ember light at #ff8a3d")
        project_profile = {"color_law": {"#ff8a3d": "ember"}}
        report = pipeline.preflight_check_shot_list(
            _VALID_ANCHOR, [approved_color_shot], project_profile=project_profile
        )
        self.assertNotIn("S01", report["color_law_warnings"])


class TestPreflightCheckShotList(unittest.TestCase):
    def test_all_valid_returns_no_errors(self):
        report = pipeline.preflight_check_shot_list(_VALID_ANCHOR, [_VALID_SHOT])
        self.assertEqual(report["anchor_errors"], [])
        self.assertEqual(report["shot_errors"], {})
        self.assertTrue(report["ok"])

    def test_bad_anchor_is_reported(self):
        report = pipeline.preflight_check_shot_list("too short", [_VALID_SHOT])
        self.assertTrue(report["anchor_errors"])
        self.assertFalse(report["ok"])

    def test_bad_shot_is_reported_under_its_own_shot_id(self):
        bad_shot = dict(_VALID_SHOT, duration_sec=-1)
        report = pipeline.preflight_check_shot_list(_VALID_ANCHOR, [bad_shot])
        self.assertIn("S01", report["shot_errors"])
        self.assertFalse(report["ok"])

    def test_one_bad_shot_among_several_does_not_hide_the_good_ones(self):
        bad_shot = dict(_VALID_SHOT, shot_id="S02", duration_sec=-1)
        report = pipeline.preflight_check_shot_list(_VALID_ANCHOR, [_VALID_SHOT, bad_shot])
        self.assertNotIn("S01", report["shot_errors"])
        self.assertIn("S02", report["shot_errors"])
        self.assertFalse(report["ok"])

    def test_axis_continuity_break_between_two_shots_is_reported(self):
        # G-1248 finding: preflight only ever called validate_shot_spec
        # per-shot -- it never actually called check_axis_continuity, so a
        # screen-flip across a frame-chained cut slipped through for free.
        prev = dict(_VALID_SHOT, shot_id="S01",
                    screen_axis={"subject_side": "left", "facing_direction": "right"})
        flipped = dict(_VALID_SHOT, shot_id="S02", continuity_mode="FRAME_CHAIN_FROM_PREVIOUS",
                       screen_axis={"subject_side": "right", "facing_direction": "left"})
        report = pipeline.preflight_check_shot_list(_VALID_ANCHOR, [prev, flipped])
        self.assertFalse(report["ok"])
        self.assertIn("S02", report["shot_errors"])
        self.assertTrue(any("axis" in e.lower() for e in report["shot_errors"]["S02"]))

    def test_7slot_prompt_errors_are_reported_when_the_shot_has_one(self):
        # Real shots from scene_pipeline.py store the compiled 7-slot text
        # under shot["prompt"] (see scene_pipeline.py's _write_prompt()) --
        # not under "compiled_7slot_motion_prompt". Before this test, preflight
        # only ever looked for the latter key, so validate_7slot_prompt()
        # never actually ran against a real generated shot.
        shot_with_bad_prompt = dict(_VALID_SHOT, prompt="too short")
        report = pipeline.preflight_check_shot_list(_VALID_ANCHOR, [shot_with_bad_prompt])
        self.assertFalse(report["ok"])
        self.assertTrue(any("missing required slot" in e for e in report["shot_errors"]["S01"]))

    def test_director_prompt_one_shot_sheet_contradiction_is_reported(self):
        # shot_spec.validate_director_prompt existed and was tested, but
        # preflight never called it -- the exact same class of gap as the
        # 7-slot one above. A real self-contradictory prompt (ONE SHOT, no
        # cuts + a sheet hard-cut instruction) was generated for real
        # credits before this was caught by eye; this test proves preflight
        # now catches it first.
        director_prompt = (
            "SOUND. A gasp.\n\n"
            "REFERENCE SHEET. One man at a desk. Hard cut from the sheet "
            "straight into the shot -- never show the sheet again.\n\n"
            "4-second clip.\n\nCHARACTERS. Developer.\n\n"
            "EDITING. ONE SHOT, no cuts. Static locked-off camera.\n\n"
            "LOOK. Anime.\n\nSHOTS.\n0.0s MEDIUM: He clutches his chest.\n\n"
            "TALK. Nobody speaks."
        )
        shot = dict(_VALID_SHOT, prompt=director_prompt)
        report = pipeline.preflight_check_shot_list(_VALID_ANCHOR, [shot])
        self.assertFalse(report["ok"])
        self.assertTrue(any("ONE SHOT" in e and "sheet" in e
                             for e in report["shot_errors"]["S01"]))

    def test_pacing_warnings_do_not_affect_ok_but_are_reported(self):
        # G-1248 Anti-Monotony Gate: a directorial warning, not a hard
        # error -- it must not flip `ok` to False.
        shots = [dict(_VALID_SHOT, shot_id=f"S{i}", duration_sec=4.5) for i in range(4)]
        report = pipeline.preflight_check_shot_list(_VALID_ANCHOR, shots)
        self.assertTrue(report["ok"])
        self.assertEqual(len(report["pacing_warnings"]), 1)

    def test_era_environment_coherence_errors_are_reported_under_their_shot_id(self):
        bad = dict(_VALID_SHOT, environment_lock="cold, muddy swamp at early dawn",
                   action="Developer slumps over his mechanical keyboard at 03:14.")
        report = pipeline.preflight_check_shot_list(_VALID_ANCHOR, [bad])
        self.assertFalse(report["ok"])
        self.assertTrue(any("modern-Earth" in e for e in report["shot_errors"]["S01"]))

    def test_world_rules_path_violation_is_reported_under_its_shot_id(self):
        # G-1257 follow-up: tonight's real hand-written-prompt mistakes
        # (fire removed entirely, an invented second console on a hut)
        # would have been caught for $0 if this check had existed.
        import json
        import os
        import tempfile
        rules_path = os.path.join(tempfile.gettempdir(), "test_world_rules_pipeline.json")
        with open(rules_path, "w", encoding="utf-8") as fh:
            json.dump({"rules": [{
                "id": "flame_must_be_visible", "trigger": r"\bpot\b",
                "required": [r"\bflame\b", r"\bfire\b"],
            }]}, fh)
        try:
            bad = dict(_VALID_SHOT, prompt="A small cooking pot resting on cold ashes.")
            report = pipeline.preflight_check_shot_list(
                _VALID_ANCHOR, [bad], world_rules_path=rules_path)
            self.assertFalse(report["ok"])
            self.assertTrue(any("flame_must_be_visible" in e for e in report["shot_errors"]["S01"]))
        finally:
            os.remove(rules_path)

    def test_world_rules_path_omitted_skips_the_check_without_crashing(self):
        report = pipeline.preflight_check_shot_list(_VALID_ANCHOR, [_VALID_SHOT])
        self.assertTrue(report["ok"])


_DEATH_PREMISE = (
    "He dies at his desk at 03:14, slumped over his keyboard. He wakes up face-down in "
    "the mud of a medieval slum, reborn as a twelve-year-old orphan."
)


class TestCheckAvantSplit(unittest.TestCase):
    """G-1253: a reincarnation premise must produce at least one is_avant=True
    (pre-transition) shot and at least one is_avant=False (post-transition)
    shot, in two physically different [ENVIRONMENT LOCK] worlds -- otherwise
    a fast model silently merges both worlds into one scene."""

    def test_non_transition_premise_requires_nothing(self):
        self.assertEqual(pipeline.check_avant_split("A quiet day at the forge.", []), [])

    def test_transition_premise_with_no_avant_shot_at_all_is_rejected(self):
        shots = [dict(_VALID_SHOT, environment_lock="narrow muddy medieval slum alley")]
        errors = pipeline.check_avant_split(_DEATH_PREMISE, shots)
        self.assertTrue(any("is_avant=True" in e for e in errors))

    def test_transition_premise_with_only_avant_shots_is_rejected(self):
        shots = [dict(_VALID_SHOT, is_avant=True, environment_lock="a dim apartment bedroom")]
        errors = pipeline.check_avant_split(_DEATH_PREMISE, shots)
        self.assertTrue(any("is_avant=True" in e for e in errors) or
                         any("every shot" in e for e in errors))

    def test_transition_premise_with_avant_and_post_sharing_one_environment_is_rejected(self):
        shots = [
            dict(_VALID_SHOT, shot_id="S01", is_avant=True, environment_lock="cold, muddy swamp at dawn"),
            dict(_VALID_SHOT, shot_id="S02", is_avant=False, environment_lock="cold, muddy swamp at dawn"),
        ]
        errors = pipeline.check_avant_split(_DEATH_PREMISE, shots)
        self.assertTrue(any("share" in e for e in errors))

    def test_transition_premise_with_properly_split_scenes_has_no_errors(self):
        shots = [
            dict(_VALID_SHOT, shot_id="S01", is_avant=True, environment_lock="a dim apartment bedroom"),
            dict(_VALID_SHOT, shot_id="S02", is_avant=False, environment_lock="narrow muddy medieval slum alley"),
        ]
        self.assertEqual(pipeline.check_avant_split(_DEATH_PREMISE, shots), [])

    def test_preflight_wires_in_avant_split_errors_when_premise_is_passed(self):
        shots = [dict(_VALID_SHOT, environment_lock="narrow muddy medieval slum alley")]
        report = pipeline.preflight_check_shot_list(_VALID_ANCHOR, shots, premise=_DEATH_PREMISE)
        self.assertFalse(report["ok"])
        self.assertTrue(any("is_avant=True" in e for e in report["avant_errors"]))

    def test_preflight_without_a_premise_argument_skips_the_avant_check(self):
        shots = [dict(_VALID_SHOT, environment_lock="narrow muddy medieval slum alley")]
        report = pipeline.preflight_check_shot_list(_VALID_ANCHOR, shots)
        self.assertEqual(report["avant_errors"], [])


if __name__ == "__main__":
    unittest.main()


class TestMinimumCutsForClimaxWiredIntoPreflight(unittest.TestCase):
    """2026-12-26: a Ten (climax) scene under-cut to 1 shot is now
    reported alongside the existing (over-cutting) pacing_warnings --
    see shot_spec.check_minimum_cuts_for_climax. Advisory, like
    check_pacing_rhythm: never flips `ok` to False."""

    def test_a_ten_scene_with_one_shot_is_reported_as_a_pacing_warning(self):
        shot = dict(_VALID_SHOT, shot_id="sc02_sh01", scene_id="sc02")
        scenes = [{"scene_id": "sc02", "function": "Ten"}]
        report = pipeline.preflight_check_shot_list(_VALID_ANCHOR, [shot], scenes=scenes)
        self.assertTrue(report["ok"])
        self.assertEqual(len(report["pacing_warnings"]), 1)
        self.assertIn("sc02", report["pacing_warnings"][0])

    def test_no_scenes_argument_does_not_crash_and_adds_no_warning(self):
        shot = dict(_VALID_SHOT, shot_id="sc02_sh01", scene_id="sc02")
        report = pipeline.preflight_check_shot_list(_VALID_ANCHOR, [shot])
        self.assertEqual(report["pacing_warnings"], [])


class TestMinorSafetyScanWiredIntoPreflight(unittest.TestCase):
    """minor_safety_check.py was written and tested but never actually
    called from preflight -- exactly the "dead code presented as live"
    pattern both comparative reviews warned about. Advisory, like the
    other warning lists: never flips `ok` to False, since the real
    decision (publish or not) stays a human sign-off, not an automated gate."""

    def test_a_shot_combining_a_minor_term_and_a_graphic_term_is_reported(self):
        prompt = (
            "[CAMERA & LENS] close-up, 35mm\n"
            "[SUBJECT & SCREEN AXIS] subject left, facing right. "
            "twelve-year-old boy stares at the blood-soaked ground\n"
            "[SINGLE ACTION TRAJECTORY] boy flinches back\n"
            "[SECONDARY PHYSICS] dust settles\n"
            "[LIGHTING & PALETTE] dim grey light\n"
            "[ENVIRONMENT LOCK] a quiet stone chamber\n"
            "[STABILITY CONSTRAINTS] clean linework, no text/UI"
        )
        shot = dict(_VALID_SHOT, shot_id="S01", prompt=prompt)
        report = pipeline.preflight_check_shot_list(_VALID_ANCHOR, [shot])
        self.assertTrue(report["ok"])
        self.assertEqual(report["minor_safety_warnings"], ["S01"])

    def test_a_shot_with_neither_term_adds_no_warning(self):
        shot = dict(_VALID_SHOT, shot_id="S01", prompt="boy lifts his hand calmly")
        report = pipeline.preflight_check_shot_list(_VALID_ANCHOR, [shot])
        self.assertEqual(report["minor_safety_warnings"], [])

    def test_a_shot_with_no_prompt_key_does_not_crash_and_adds_no_warning(self):
        shot = dict(_VALID_SHOT, shot_id="S01")
        report = pipeline.preflight_check_shot_list(_VALID_ANCHOR, [shot])
        self.assertEqual(report["minor_safety_warnings"], [])


class TestSceneTransitionAndDialogueModeWiredIntoPreflight(unittest.TestCase):
    def test_an_invalid_transition_type_fails_preflight(self):
        shot = dict(_VALID_SHOT, shot_id="sc01_sh01", scene_id="sc01")
        scenes = [{"scene_id": "sc01", "transition_type": "crossfade"}]
        report = pipeline.preflight_check_shot_list(_VALID_ANCHOR, [shot], scenes=scenes)
        self.assertFalse(report["ok"])
        self.assertEqual(len(report["scene_errors"]), 1)
        self.assertIn("crossfade", report["scene_errors"][0])

    def test_an_invalid_dialogue_mode_fails_preflight(self):
        shot = dict(_VALID_SHOT, shot_id="sc01_sh01", scene_id="sc01")
        scenes = [{"scene_id": "sc01", "dialogue_mode": "generated_voice"}]
        report = pipeline.preflight_check_shot_list(_VALID_ANCHOR, [shot], scenes=scenes)
        self.assertFalse(report["ok"])
        self.assertEqual(len(report["scene_errors"]), 1)
        self.assertIn("generated_voice", report["scene_errors"][0])

    def test_tts_generated_scene_without_an_emotion_note_fails_preflight(self):
        shot = dict(_VALID_SHOT, shot_id="sc01_sh01", scene_id="sc01",
                    dialogue=[{"speaker": "CharacterA", "line": "Hi."}])
        scenes = [{"scene_id": "sc01", "dialogue_mode": "tts_generated"}]
        report = pipeline.preflight_check_shot_list(_VALID_ANCHOR, [shot], scenes=scenes)
        self.assertFalse(report["ok"])
        self.assertEqual(len(report["scene_errors"]), 1)

    def test_silent_mouth_postdub_scene_needs_no_emotion_note(self):
        shot = dict(_VALID_SHOT, shot_id="sc01_sh01", scene_id="sc01",
                    dialogue=[{"speaker": "CharacterA", "line": "Hi."}])
        scenes = [{"scene_id": "sc01", "dialogue_mode": "silent_mouth_postdub"}]
        report = pipeline.preflight_check_shot_list(_VALID_ANCHOR, [shot], scenes=scenes)
        self.assertEqual(report["scene_errors"], [])

    def test_a_shot_with_three_speakers_is_a_pacing_warning_not_a_hard_error(self):
        shot = dict(_VALID_SHOT, shot_id="sc01_sh01", scene_id="sc01", dialogue=[
            {"speaker": "A", "line": "x", "emotion": "calm, low voice"},
            {"speaker": "B", "line": "y", "emotion": "sharp, impatient"},
            {"speaker": "C", "line": "z", "emotion": "quiet, uncertain"},
        ])
        scenes = [{"scene_id": "sc01", "dialogue_mode": "tts_generated"}]
        report = pipeline.preflight_check_shot_list(_VALID_ANCHOR, [shot], scenes=scenes)
        self.assertTrue(report["ok"])
        self.assertEqual(len(report["pacing_warnings"]), 1)
