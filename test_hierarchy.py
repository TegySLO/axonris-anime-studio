import unittest

import hierarchy


class TestPositionCard(unittest.TestCase):
    def test_build_position_card_carries_the_full_chain_and_neighbors(self):
        card = hierarchy.build_position_card(
            episode_id="ep01", sequence_id="seq01", scene_id="sc02", beat_id="b03",
            shot_id="sh05", function="vstop v slum", prev_scene_id="sc01", next_scene_id="sc03",
        )
        self.assertEqual(card["episode_id"], "ep01")
        self.assertEqual(card["shot_id"], "sh05")
        self.assertEqual(card["function"], "vstop v slum")
        self.assertEqual(card["prev_scene_id"], "sc01")
        self.assertEqual(card["next_scene_id"], "sc03")

    def test_position_card_allows_a_missing_shot_or_beat_for_a_higher_level_persona(self):
        # Showrunner works at episode/sequence level, before any beat/shot exists.
        card = hierarchy.build_position_card(episode_id="ep01", sequence_id="seq01", function="outline")
        self.assertIsNone(card["scene_id"])
        self.assertIsNone(card["shot_id"])

    def test_validate_shot_has_position_rejects_a_shot_with_no_hierarchy_ids(self):
        shot = {"shot_id": "sh01"}
        errors = hierarchy.validate_shot_has_position(shot)
        self.assertTrue(errors)
        self.assertIn("episode_id", errors[0])

    def test_validate_shot_has_position_accepts_a_fully_positioned_shot(self):
        shot = {
            "shot_id": "sh01", "episode_id": "ep01", "sequence_id": "seq01",
            "scene_id": "sc01", "beat_id": "b01",
        }
        self.assertEqual(hierarchy.validate_shot_has_position(shot), [])


if __name__ == "__main__":
    unittest.main()
