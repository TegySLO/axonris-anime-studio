# test_episode_ledger.py -- ANALIZA-LOGICNE-VRZELI-2026-12-31.md section A +
# GLOBOKA-ANALIZA section 8 ("state ledger cez epizodo"), confirmed as the
# next-phase priority by both Claude's and Muse's independent
# recommendations (ODGOVOR-CLAUDE.md / ODGOVOR-MUSE-NA-CLAUDE).
import unittest

import episode_ledger


class TestCharacterState(unittest.TestCase):
    def test_new_ledger_has_no_characters_yet(self):
        ledger = episode_ledger.new_ledger()
        self.assertEqual(episode_ledger.get_character_state(ledger, "kai"), {})

    def test_update_then_get_returns_the_merged_state(self):
        ledger = episode_ledger.new_ledger()
        episode_ledger.update_character_state(ledger, "kai", age=12, clothing="slum rags")
        episode_ledger.update_character_state(ledger, "kai", injuries=["scraped knee"])
        state = episode_ledger.get_character_state(ledger, "kai")
        self.assertEqual(state["age"], 12)
        self.assertEqual(state["clothing"], "slum rags")
        self.assertEqual(state["injuries"], ["scraped knee"])

    def test_a_later_update_overwrites_only_the_fields_it_names(self):
        ledger = episode_ledger.new_ledger()
        episode_ledger.update_character_state(ledger, "kai", clothing="slum rags", age=12)
        episode_ledger.update_character_state(ledger, "kai", clothing="forge coat")
        state = episode_ledger.get_character_state(ledger, "kai")
        self.assertEqual(state["clothing"], "forge coat")
        self.assertEqual(state["age"], 12)


class TestPropContinuity(unittest.TestCase):
    def test_a_prop_picked_up_then_dropped_is_consistent(self):
        ledger = episode_ledger.new_ledger()
        episode_ledger.update_character_state(ledger, "kai", held_props=["ember"])
        shot_holding = {"shot_id": "sh01", "character_id": "kai", "expected_held_props": ["ember"]}
        self.assertEqual(episode_ledger.check_prop_continuity(ledger, shot_holding), [])

    def test_a_shot_expecting_a_prop_the_character_no_longer_holds_is_an_error(self):
        ledger = episode_ledger.new_ledger()
        episode_ledger.update_character_state(ledger, "kai", held_props=[])
        shot = {"shot_id": "sh02", "character_id": "kai", "expected_held_props": ["ember"]}
        errors = episode_ledger.check_prop_continuity(ledger, shot)
        self.assertTrue(errors)
        self.assertIn("ember", errors[0])


class TestCanonTagging(unittest.TestCase):
    def test_tagging_an_element_canon_is_remembered(self):
        ledger = episode_ledger.new_ledger()
        episode_ledger.tag_canon_status(ledger, "flame_never_goes_out", "canon")
        self.assertEqual(episode_ledger.get_canon_status(ledger, "flame_never_goes_out"), "canon")

    def test_an_untagged_element_has_no_status(self):
        ledger = episode_ledger.new_ledger()
        self.assertIsNone(episode_ledger.get_canon_status(ledger, "never_mentioned"))

    def test_an_invalid_status_is_rejected(self):
        ledger = episode_ledger.new_ledger()
        with self.assertRaises(ValueError):
            episode_ledger.tag_canon_status(ledger, "x", "definitely_true")

    def test_invented_cannot_silently_become_canon(self):
        # ANALIZA-LOGICNE-VRZELI A5: "Izmisljeno se ne sme tiho spremeniti v canon."
        ledger = episode_ledger.new_ledger()
        episode_ledger.tag_canon_status(ledger, "x", "invented")
        with self.assertRaises(ValueError):
            episode_ledger.tag_canon_status(ledger, "x", "canon")
        # promotion IS allowed when explicit about it
        episode_ledger.tag_canon_status(ledger, "x", "canon", allow_promotion=True)
        self.assertEqual(episode_ledger.get_canon_status(ledger, "x"), "canon")


class TestRevealState(unittest.TestCase):
    def test_a_shot_with_no_reveal_state_set_defaults_to_revealed(self):
        ledger = episode_ledger.new_ledger()
        self.assertEqual(episode_ledger.get_reveal_state(ledger, "sh01"), "revealed")

    def test_set_then_get_reveal_state(self):
        ledger = episode_ledger.new_ledger()
        episode_ledger.set_reveal_state(ledger, "sh01", "pre_reveal")
        self.assertEqual(episode_ledger.get_reveal_state(ledger, "sh01"), "pre_reveal")

    def test_once_revealed_a_shot_cannot_go_back_to_pre_reveal(self):
        # POST-SYNC P7: "pre_reveal after post-reveal ... passes [today]." This
        # is the sequencing check that closes it -- a later shot_id in the
        # given order can't un-gain what an earlier one already gained.
        ledger = episode_ledger.new_ledger()
        episode_ledger.set_reveal_state(ledger, "sh01", "revealed")
        with self.assertRaises(ValueError):
            episode_ledger.set_reveal_state(ledger, "sh02", "pre_reveal", after_shot_id="sh01")


class TestWorldState(unittest.TestCase):
    # GLOBOKA-ANALIZA-NADZOR-LOGIKA-2027-01-01.md: "kontinuiteta pisarna->
    # pot->dom->igra->smrt" -- location/time continuity across the
    # pre-reincarnation act, tracked the same way as character state.

    def test_new_ledger_has_no_world_state_yet(self):
        ledger = episode_ledger.new_ledger()
        self.assertEqual(episode_ledger.get_world_state(ledger), {})

    def test_update_then_get_world_state(self):
        ledger = episode_ledger.new_ledger()
        episode_ledger.update_world_state(ledger, location="pisarna", time_of_day="night")
        self.assertEqual(episode_ledger.get_world_state(ledger)["location"], "pisarna")

    def test_time_progressing_through_a_location_sequence_passes(self):
        sequence = [
            {"location": "pisarna", "time_min": 0},
            {"location": "pot", "time_min": 5},
            {"location": "dom", "time_min": 20},
            {"location": "igra", "time_min": 40},
            {"location": "smrt", "time_min": 194},
        ]
        self.assertEqual(episode_ledger.check_time_progresses(sequence), [])

    def test_time_going_backward_is_an_error(self):
        sequence = [
            {"location": "pisarna", "time_min": 10},
            {"location": "pot", "time_min": 5},
        ]
        errors = episode_ledger.check_time_progresses(sequence)
        self.assertTrue(errors)
        self.assertIn("pot", errors[0])


if __name__ == "__main__":
    unittest.main()
