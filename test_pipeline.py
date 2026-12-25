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


if __name__ == "__main__":
    unittest.main()
