# test_pre_generation_gate.py -- PREGLED-PRED-GENERIRANJEM-2027-01-01.md's
# checklist before spending real credits on a block. Only the genuinely
# mechanical items are covered here (color law, single location per
# block, end-frame/start-frame chain continuity) -- face consistency,
# exact notification text, sound plan and the budget number are either
# story content (not mine to invent) or need a persona/decision that
# doesn't exist yet, and are left out on purpose (see ODGOVOR-CLAUDE-3).
import unittest

import pre_generation_gate

_PROJECT_PROFILE = {"color_law": {"#15100c": "obsidian", "#ff8a3d": "molten-orange"}}


class TestColorLawCheck(unittest.TestCase):
    def test_a_hex_color_outside_the_project_color_law_is_flagged(self):
        errors = pre_generation_gate.check_color_law("a cold #6e8894 light in the corner", _PROJECT_PROFILE)
        self.assertTrue(errors)
        self.assertIn("#6e8894", errors[0])

    def test_only_approved_hex_colors_pass(self):
        errors = pre_generation_gate.check_color_law("warm #ff8a3d glow against #15100c shadow", _PROJECT_PROFILE)
        self.assertEqual(errors, [])

    def test_text_with_no_hex_codes_passes(self):
        self.assertEqual(pre_generation_gate.check_color_law("a quiet office at night", _PROJECT_PROFILE), [])


class TestSingleLocationPerBlock(unittest.TestCase):
    def test_a_block_whose_shots_share_one_location_passes(self):
        shots = [{"location": "pisarna"}, {"location": "pisarna"}]
        self.assertEqual(pre_generation_gate.check_single_location_per_block(shots), [])

    def test_a_block_spanning_two_locations_is_flagged(self):
        shots = [{"location": "pisarna"}, {"location": "pot"}]
        errors = pre_generation_gate.check_single_location_per_block(shots)
        self.assertTrue(errors)
        self.assertIn("pisarna", errors[0])
        self.assertIn("pot", errors[0])


class TestBlockShotAngles(unittest.TestCase):
    # UPDATE-KADRI-KOTI-2027-01-02.md (Yugi): a block's shots must each use
    # a different camera angle -- the same angle twice in a row reads as a
    # glitch (no real cut happened), not an edit.
    def test_three_shots_each_with_a_different_angle_pass(self):
        shots = [
            {"shot_id": "s1", "camera_angle": "wide"},
            {"shot_id": "s2", "camera_angle": "close-up"},
            {"shot_id": "s3", "camera_angle": "over-the-shoulder"},
        ]
        self.assertEqual(pre_generation_gate.check_block_shot_angles(shots), [])

    def test_the_same_angle_twice_in_a_row_is_flagged_as_a_glitch(self):
        shots = [
            {"shot_id": "s1", "camera_angle": "wide"},
            {"shot_id": "s2", "camera_angle": "wide"},
        ]
        errors = pre_generation_gate.check_block_shot_angles(shots)
        self.assertTrue(errors)
        self.assertIn("s2", errors[0])
        self.assertIn("glitch", errors[0])

    def test_a_missing_camera_angle_is_flagged_rather_than_silently_skipped(self):
        shots = [{"shot_id": "s1"}, {"shot_id": "s2", "camera_angle": "wide"}]
        errors = pre_generation_gate.check_block_shot_angles(shots)
        self.assertTrue(errors)
        self.assertIn("s1", errors[0])

    def test_a_single_shot_has_nothing_to_compare(self):
        self.assertEqual(
            pre_generation_gate.check_block_shot_angles([{"shot_id": "s1", "camera_angle": "wide"}]), []
        )


class TestBlockChainContinuity(unittest.TestCase):
    def test_matching_end_and_start_frames_pass(self):
        blocks = [{"block_id": "blk01", "end_frame": "office_empty_final"}, {"block_id": "blk02", "start_frame": "office_empty_final"}]
        self.assertEqual(pre_generation_gate.check_block_chain_continuity(blocks), [])

    def test_mismatched_end_and_start_frames_are_flagged(self):
        blocks = [{"block_id": "blk01", "end_frame": "office_empty_final"}, {"block_id": "blk02", "start_frame": "street_wide"}]
        errors = pre_generation_gate.check_block_chain_continuity(blocks)
        self.assertTrue(errors)
        self.assertIn("blk02", errors[0])

    def test_a_single_block_has_no_chain_to_check(self):
        self.assertEqual(pre_generation_gate.check_block_chain_continuity([{"block_id": "blk01", "end_frame": "x"}]), [])


if __name__ == "__main__":
    unittest.main()
