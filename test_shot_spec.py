# test_shot_spec.py -- TDD for the ShotSpec schema validator (anime studio
# pipeline, Phase 1 of G-1247). Grounded in real production rules from
# studio_knowledge/*.md (180-degree axis, 7-slot prompt, audio pre-lay) --
# see those files for the sourced reasoning behind each check.
import unittest
import shot_spec


def _valid_shot(**overrides) -> dict:
    shot = {
        "shot_id": "ep00_sc02_sh03",
        "duration_sec": 5.0,
        "render_tier": "HIGGSFIELD_SAKUGA_1080P",
        "continuity_mode": "NEW_SCENE",
        "screen_axis": {"subject_side": "left", "facing_direction": "right"},
        "compiled_7slot_motion_prompt": (
            "[CAMERA & LENS] Low-angle medium shot, slow dolly-in, 35mm. "
            "[SUBJECT & SCREEN AXIS] Axonris left-of-center facing right. "
            "[SINGLE ACTION TRAJECTORY] Raises right arm, gauntlet ignites. "
            "[SECONDARY PHYSICS] Coat hem drifts left in rising heat haze. "
            "[LIGHTING & PALETTE] Warm #ff8a3d rim light from right against #15100c shadow. "
            "[ENVIRONMENT LOCK] Obsidian forge chamber, cracked stone floor. "
            "[STABILITY CONSTRAINTS] Consistent proportions, no text, no UI."
        ),
    }
    shot.update(overrides)
    return shot


class TestValidateShotSpec(unittest.TestCase):
    def test_a_fully_valid_shot_has_no_errors(self):
        self.assertEqual(shot_spec.validate_shot_spec(_valid_shot()), [])

    def test_missing_shot_id_is_an_error(self):
        shot = _valid_shot()
        del shot["shot_id"]
        errors = shot_spec.validate_shot_spec(shot)
        self.assertTrue(any("shot_id" in e for e in errors))

    def test_non_positive_duration_is_an_error(self):
        errors = shot_spec.validate_shot_spec(_valid_shot(duration_sec=0))
        self.assertTrue(any("duration_sec" in e for e in errors))

    def test_unknown_render_tier_is_an_error(self):
        errors = shot_spec.validate_shot_spec(_valid_shot(render_tier="GPU_MAGIC"))
        self.assertTrue(any("render_tier" in e for e in errors))

    def test_unknown_continuity_mode_is_an_error(self):
        errors = shot_spec.validate_shot_spec(_valid_shot(continuity_mode="TELEPORT"))
        self.assertTrue(any("continuity_mode" in e for e in errors))

    def test_screen_axis_with_invalid_side_is_an_error(self):
        shot = _valid_shot()
        shot["screen_axis"] = {"subject_side": "center", "facing_direction": "right"}
        errors = shot_spec.validate_shot_spec(shot)
        self.assertTrue(any("screen_axis" in e for e in errors))

    def test_missing_screen_axis_is_an_error(self):
        shot = _valid_shot()
        del shot["screen_axis"]
        errors = shot_spec.validate_shot_spec(shot)
        self.assertTrue(any("screen_axis" in e for e in errors))


class TestValidate7SlotPrompt(unittest.TestCase):
    def test_a_prompt_with_all_7_slots_has_no_errors(self):
        prompt = _valid_shot()["compiled_7slot_motion_prompt"]
        self.assertEqual(shot_spec.validate_7slot_prompt(prompt), [])

    def test_missing_one_slot_is_reported_by_name(self):
        prompt = _valid_shot()["compiled_7slot_motion_prompt"].replace(
            "[SECONDARY PHYSICS] Coat hem drifts left in rising heat haze. ", ""
        )
        errors = shot_spec.validate_7slot_prompt(prompt)
        self.assertEqual(len(errors), 1)
        self.assertIn("SECONDARY PHYSICS", errors[0])

    def test_empty_prompt_reports_all_7_missing_slots(self):
        errors = shot_spec.validate_7slot_prompt("")
        self.assertEqual(len(errors), 7)


class TestCheckAxisContinuity(unittest.TestCase):
    def test_matching_axis_on_a_frame_chained_cut_has_no_errors(self):
        prev = _valid_shot(screen_axis={"subject_side": "left", "facing_direction": "right"})
        nxt = _valid_shot(continuity_mode="FRAME_CHAIN_FROM_PREVIOUS",
                           screen_axis={"subject_side": "left", "facing_direction": "right"})
        self.assertEqual(shot_spec.check_axis_continuity(prev, nxt), [])

    def test_flipped_axis_on_a_frame_chained_cut_is_an_error(self):
        # The exact bug studio_knowledge/04_sakuga_cinematography.md warns
        # about: facing_direction silently flips between two "continuous"
        # shots -- the screen-flip continuity break.
        prev = _valid_shot(screen_axis={"subject_side": "left", "facing_direction": "right"})
        nxt = _valid_shot(continuity_mode="FRAME_CHAIN_FROM_PREVIOUS",
                           screen_axis={"subject_side": "right", "facing_direction": "left"})
        errors = shot_spec.check_axis_continuity(prev, nxt)
        self.assertEqual(len(errors), 1)
        self.assertIn("axis", errors[0].lower())

    def test_flipped_axis_is_allowed_when_explicitly_marked_as_a_reset(self):
        prev = _valid_shot(screen_axis={"subject_side": "left", "facing_direction": "right"})
        nxt = _valid_shot(continuity_mode="FRAME_CHAIN_FROM_PREVIOUS",
                           screen_axis={"subject_side": "right", "facing_direction": "left"},
                           axis_reset_neutral_shot=True)
        self.assertEqual(shot_spec.check_axis_continuity(prev, nxt), [])

    def test_a_new_scene_is_never_checked_against_the_previous_axis(self):
        prev = _valid_shot(screen_axis={"subject_side": "left", "facing_direction": "right"})
        nxt = _valid_shot(continuity_mode="NEW_SCENE",
                           screen_axis={"subject_side": "right", "facing_direction": "left"})
        self.assertEqual(shot_spec.check_axis_continuity(prev, nxt), [])


if __name__ == "__main__":
    unittest.main()
