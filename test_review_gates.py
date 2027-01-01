# test_review_gates.py -- VODENJE-UPORABNIKA-VRATA-PREGLEDA-2027-01-01.md:
# "nic ne gre k uporabniku, dokler ne gre skozi vrata". One function that
# runs the deterministic gates (tempo, monologue, character depth) over a
# proposed outline + characters, so nothing slips through with only some
# of the checks applied.
import unittest

import review_gates


def _generic_outline_beat():
    return {"beat_id": "b01", "start_sec": 0, "end_sec": 10, "is_establishing": False, "is_silence": False, "monologue_lines": 1, "monologue": [{"speaker": "kai", "line": "Let me explain how this world works.", "onset": 0.0, "duration": 2.0}]}


def _generic_character():
    return {"name": "Kai"}


class TestRunReviewGates(unittest.TestCase):
    def test_a_rushed_generic_episode_fails_every_gate_at_once(self):
        report = review_gates.run_review_gates(
            beats=[_generic_outline_beat()], format_id="20min", characters=[_generic_character()],
        )
        self.assertFalse(report["ok"])
        self.assertTrue(report["tempo_errors"])
        self.assertTrue(report["character_errors"])
        self.assertTrue(report["monologue_warnings"])

    def test_a_fixed_episode_passes_every_gate(self):
        fixed_beats = [
            {"beat_id": "b01", "start_sec": 0, "end_sec": 30, "is_establishing": True, "is_silence": False, "monologue_lines": 1,
             "monologue": [{"speaker": "kai", "line": "Everything except let us rest.", "onset": 0.0, "duration": 2.0}]},
            {"beat_id": "b02", "start_sec": 30, "end_sec": 60, "is_establishing": False, "is_silence": True, "monologue_lines": 0, "monologue": []},
        ]
        fixed_character = {
            "name": "Kai",
            "concrete_job": "fixes the fake 'Done!' status the AI overlords report each morning",
            "concrete_bond": "the old woman who keeps a single flame lit by the firepit",
            "concrete_goal_reason": "the flame is the only thing in the slum that isn't a lie",
        }
        report = review_gates.run_review_gates(beats=fixed_beats, format_id="20min", characters=[fixed_character])
        self.assertTrue(report["ok"])
        self.assertEqual(report["tempo_errors"], [])
        self.assertEqual(report["character_errors"], {})
        self.assertEqual(report["monologue_warnings"], [])


if __name__ == "__main__":
    unittest.main()
