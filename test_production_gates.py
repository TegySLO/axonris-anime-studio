import unittest

import production_gates as pg


class TestSakkanCheckIdentityConsistency(unittest.TestCase):
    def test_shot_containing_canonical_phrase_is_consistent(self):
        shots = [{"shot_id": "sc01_sh01", "prompt": "... twelve-year-old boy with pale skin ... rest"}]
        result = pg.sakkan_check_identity_consistency(shots, "twelve-year-old boy with pale skin")
        self.assertEqual(result["consistent"], ["sc01_sh01"])
        self.assertEqual(result["drifted"], [])

    def test_shot_missing_canonical_phrase_is_drifted(self):
        shots = [{"shot_id": "sc01_sh02", "prompt": "... a grown man with broad shoulders ..."}]
        result = pg.sakkan_check_identity_consistency(shots, "twelve-year-old boy with pale skin")
        self.assertEqual(result["consistent"], [])
        self.assertEqual(result["drifted"], ["sc01_sh02"])

    def test_shot_explicitly_marked_pre_reveal_is_exempt_from_the_check(self):
        shots = [{"shot_id": "sc01_sh01", "prompt": "... a grown man ...", "pre_reveal": True}]
        result = pg.sakkan_check_identity_consistency(shots, "twelve-year-old boy with pale skin")
        self.assertEqual(result["consistent"], [])
        self.assertEqual(result["drifted"], [])
        self.assertEqual(result["exempt"], ["sc01_sh01"])

    def test_empty_shot_list_returns_all_empty_lists(self):
        result = pg.sakkan_check_identity_consistency([], "anything")
        self.assertEqual(result, {"consistent": [], "drifted": [], "exempt": []})


class TestEnshutsuApproveForGeneration(unittest.TestCase):
    def test_approved_when_budget_ok_no_color_leaks_and_all_shots_valid(self):
        result = pg.enshutsu_approve_for_generation(
            budget_ok=True, color_leak_shot_ids=[], invalid_shot_ids=[],
        )
        self.assertTrue(result["approved"])
        self.assertEqual(result["blockers"], [])

    def test_blocked_when_over_budget(self):
        result = pg.enshutsu_approve_for_generation(
            budget_ok=False, color_leak_shot_ids=[], invalid_shot_ids=[],
        )
        self.assertFalse(result["approved"])
        self.assertIn("over budget", result["blockers"][0])

    def test_blocked_when_color_leak_found_names_the_shot(self):
        result = pg.enshutsu_approve_for_generation(
            budget_ok=True, color_leak_shot_ids=["sc01_sh02"], invalid_shot_ids=[],
        )
        self.assertFalse(result["approved"])
        self.assertIn("sc01_sh02", result["blockers"][0])

    def test_blocked_when_invalid_shot_found_names_the_shot(self):
        result = pg.enshutsu_approve_for_generation(
            budget_ok=True, color_leak_shot_ids=[], invalid_shot_ids=["sc01_sh03"],
        )
        self.assertFalse(result["approved"])
        self.assertIn("sc01_sh03", result["blockers"][0])

    def test_lists_every_blocker_not_just_the_first(self):
        result = pg.enshutsu_approve_for_generation(
            budget_ok=False, color_leak_shot_ids=["sc01_sh02"], invalid_shot_ids=["sc01_sh03"],
        )
        self.assertFalse(result["approved"])
        self.assertEqual(len(result["blockers"]), 3)


if __name__ == "__main__":
    unittest.main()
