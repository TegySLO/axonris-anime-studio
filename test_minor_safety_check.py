import unittest

import minor_safety_check as msc


class TestScanShotForMinorSafetyRisk(unittest.TestCase):
    def test_minor_term_alone_is_not_flagged(self):
        result = msc.scan_shot_for_minor_safety_risk(
            "twelve-year-old boy lifts his hand, runes flicker above his palm"
        )
        self.assertFalse(result["flagged"])

    def test_graphic_term_alone_is_not_flagged(self):
        result = msc.scan_shot_for_minor_safety_risk(
            "a soldier's wound bleeds as blood pools on the stone floor"
        )
        self.assertFalse(result["flagged"])

    def test_minor_and_graphic_terms_together_are_flagged(self):
        result = msc.scan_shot_for_minor_safety_risk(
            "twelve-year-old boy stares at the wound as blood pools nearby"
        )
        self.assertTrue(result["flagged"])
        self.assertIn("twelve-year-old", result["minor_terms_found"])
        self.assertIn("blood", result["graphic_terms_found"])

    def test_match_is_case_insensitive(self):
        result = msc.scan_shot_for_minor_safety_risk("TWELVE-YEAR-OLD BOY SEES BLOOD")
        self.assertTrue(result["flagged"])

    def test_substring_inside_an_unrelated_word_does_not_false_positive(self):
        # "kid" must not match inside "kidney", "blood" must not match inside "bloodhound"
        result = msc.scan_shot_for_minor_safety_risk(
            "the kidney-shaped lake reflects a bloodhound running past"
        )
        self.assertFalse(result["flagged"])


class TestScanShotsForMinorSafetyRisk(unittest.TestCase):
    def test_returns_only_the_flagged_shot_ids(self):
        shots = [
            {"shot_id": "sc01_sh01", "prompt": "twelve-year-old boy lifts his hand calmly"},
            {"shot_id": "sc01_sh02", "prompt": "twelve-year-old boy stares at the blood-soaked ground"},
        ]
        result = msc.scan_shots_for_minor_safety_risk(shots)
        self.assertEqual(result["flagged_shot_ids"], ["sc01_sh02"])
        self.assertTrue(result["requires_human_signoff"])

    def test_no_flags_means_no_signoff_required(self):
        shots = [{"shot_id": "sc01_sh01", "prompt": "twelve-year-old boy lifts his hand calmly"}]
        result = msc.scan_shots_for_minor_safety_risk(shots)
        self.assertEqual(result["flagged_shot_ids"], [])
        self.assertFalse(result["requires_human_signoff"])

    def test_empty_shot_list_is_not_an_error(self):
        result = msc.scan_shots_for_minor_safety_risk([])
        self.assertEqual(result["flagged_shot_ids"], [])
        self.assertFalse(result["requires_human_signoff"])


if __name__ == "__main__":
    unittest.main()
