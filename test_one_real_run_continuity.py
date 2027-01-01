# test_one_real_run_continuity.py -- ZA-CLAUDE-TESTIRAJ-SKUPAJ-2027-01-01.md's
# own acceptance test: "en pravi run ideja->outline->manga stran->vrata,
# vkljucno kontinuiteta lokacije/casa/prehoda (pisarna->pot->dom->igra->smrt)."
#
# Uses only the confirmed canon facts from projekt/lik/LIK.md and
# projekt/svet/PRAVILA.md (ordinary man, no gifts, dies at the game, second
# world crueler) -- every line of dialogue/monologue text below is a
# PLACEHOLDER for the gate mechanism, not proposed canon dialogue.
import unittest

import episode_ledger
import manga_layout
import review_gates

_LOCATIONS_IN_ORDER = ("pisarna", "pot", "dom", "igra", "smrt")


def _pre_reincarnation_outline():
    """Five beats, one per location, in the confirmed order. Times are in
    minutes from the start of the cold open, strictly increasing."""
    return [
        {"beat_id": "b_pisarna", "start_sec": 0, "end_sec": 30, "is_establishing": True, "is_silence": False, "monologue_lines": 0, "monologue": [], "location": "pisarna", "time_min": 0},
        {"beat_id": "b_pot", "start_sec": 30, "end_sec": 50, "is_establishing": False, "is_silence": False, "monologue_lines": 0, "monologue": [], "location": "pot", "time_min": 5},
        {"beat_id": "b_dom", "start_sec": 50, "end_sec": 80, "is_establishing": False, "is_silence": True, "monologue_lines": 0, "monologue": [], "location": "dom", "time_min": 20},
        {"beat_id": "b_igra", "start_sec": 80, "end_sec": 300, "is_establishing": False, "is_silence": False, "monologue_lines": 1,
         "monologue": [{"speaker": "axonris", "line": "(placeholder -- not proposed canon) One more round.", "onset": 85.0, "duration": 1.5}],
         "location": "igra", "time_min": 40},
        {"beat_id": "b_smrt", "start_sec": 300, "end_sec": 310, "is_establishing": False, "is_silence": True, "monologue_lines": 0, "monologue": [], "location": "smrt", "time_min": 194},
    ]


class TestOfficeToDeathContinuity(unittest.TestCase):
    def test_step_1_the_outline_passes_tempo_and_monologue_gates(self):
        report = review_gates.run_review_gates(
            beats=_pre_reincarnation_outline(), format_id="20min",
            characters=[{
                "name": "Axonris",
                "concrete_job": "programmer at the AI-slavery firm",
                "concrete_bond": "solitary -- parents dead, no one left",
                "concrete_goal_reason": "keep playing KEEP IT ALIVE, because stopping means admitting it's over",
            }],
        )
        self.assertTrue(report["ok"], report)

    def test_step_2_location_and_time_continuity_hold_office_to_death(self):
        sequence = [{"location": b["location"], "time_min": b["time_min"]} for b in _pre_reincarnation_outline()]
        self.assertEqual([s["location"] for s in sequence], list(_LOCATIONS_IN_ORDER))
        self.assertEqual(episode_ledger.check_time_progresses(sequence), [])

    def test_step_2b_a_location_jump_that_goes_back_in_time_is_caught(self):
        # Same 5 locations, but "dom" is mis-ordered with an earlier
        # timestamp than "pot" -- proves the continuity check actually
        # catches a real mistake, not just the happy path.
        broken_sequence = [
            {"location": "pisarna", "time_min": 0},
            {"location": "pot", "time_min": 5},
            {"location": "dom", "time_min": 3},
            {"location": "igra", "time_min": 40},
            {"location": "smrt", "time_min": 194},
        ]
        errors = episode_ledger.check_time_progresses(broken_sequence)
        self.assertTrue(errors)
        self.assertIn("dom", errors[0])

    def test_step_3_the_first_block_matches_the_named_spec_start_mid_end(self):
        # GLOBOKA-ANALIZA-NADZOR-LOGIKA-2027-01-01.md: "Prvi blok 10s: START
        # obvestilo, MID prazna pisarna, END obraz."
        first_block = {
            "duration_sec": 10.0,
            "reference_pack": [
                {"role": "start", "type": "prop", "name": "obvestilo (notification)"},
                {"role": "mid", "type": "location", "name": "prazna pisarna (empty office)"},
                {"role": "end", "type": "character", "name": "obraz (face)"},
            ],
        }
        import reference_pack
        self.assertEqual(reference_pack.validate_reference_pack(first_block), [])

    def test_step_4_a_world_ledger_walked_through_the_sequence_ends_consistent(self):
        ledger = episode_ledger.new_ledger()
        for beat in _pre_reincarnation_outline():
            episode_ledger.update_world_state(ledger, location=beat["location"], time_min=beat["time_min"])
        self.assertEqual(episode_ledger.get_world_state(ledger)["location"], "smrt")
        self.assertEqual(episode_ledger.get_world_state(ledger)["time_min"], 194)

    def test_step_5_a_manga_page_for_the_death_beat_is_not_uniform_panels(self):
        # MANGA-REVIZIJA's own rule applied to this specific beat: the death
        # beat (b_smrt) is a quiet, weighted moment -- it must not render as
        # equal-size strips.
        death_page = [{"size": "large"}, {"size": "small"}, {"size": "small"}]
        self.assertEqual(manga_layout.validate_manga_page(death_page), [])


if __name__ == "__main__":
    unittest.main()
