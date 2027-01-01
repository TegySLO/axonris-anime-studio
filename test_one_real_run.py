# test_one_real_run.py -- ODGOVOR-MUSE-NA-CLAUDE-2027-01-01.md's own
# acceptance test for this phase: "En pravi run: ideja -> outline -> vrata
# pregleda -> popravek, sicer so moduli otoki." This is that run, fully
# deterministic (no live LLM call -- Enshutsu/Script Editor personas don't
# exist yet), proving the gates combine into one real decision on one
# coherent scenario instead of scattered unit fixtures.
import unittest

import review_gates

_IDEA = "A programmer dies at 3:14am at his desk and wakes up as a boy in a slum."


class TestOneRealRunIdeaToOutlineToGateToFix(unittest.TestCase):
    def test_step_1_a_rushed_first_draft_fails_review(self):
        # A first-draft outline/character exactly like the real v1 mistake:
        # everything in one beat, no establishing, no silence, a generic
        # character, and a monologue that explains the world instead of
        # showing it.
        first_draft_beats = [{
            "beat_id": "b01", "start_sec": 0, "end_sec": 10,
            "is_establishing": False, "is_silence": False, "monologue_lines": 1,
            "monologue": [{
                "speaker": "kai", "line": "Let me explain how this world works: the AI runs everything and I used to be a programmer.",
                "onset": 0.0, "duration": 4.0,
            }],
        }]
        first_draft_character = {"name": "Kai"}

        report = review_gates.run_review_gates(
            beats=first_draft_beats, format_id="20min", characters=[first_draft_character],
        )

        self.assertFalse(report["ok"])
        self.assertTrue(any("establishing" in e for e in report["tempo_errors"]))
        self.assertTrue(any("silence" in e for e in report["tempo_errors"]))
        self.assertTrue(any("exposition" in w for w in report["monologue_warnings"]))
        self.assertIn("Kai", report["character_errors"])
        self.assertEqual(len(report["character_errors"]["Kai"]), 3)

    def test_step_2_the_fixed_draft_passes_review(self):
        # Same idea, now with an establishing beat, a silence beat, a
        # counterpoint monologue line (what the picture can't show), and a
        # character with a concrete job/bond/reason -- the fix a real
        # Enshutsu/Script Editor pass would demand before this ever reaches Yugi.
        fixed_beats = [
            {
                "beat_id": "b01", "start_sec": 0, "end_sec": 30,
                "is_establishing": True, "is_silence": False, "monologue_lines": 0, "monologue": [],
            },
            {
                "beat_id": "b02", "start_sec": 30, "end_sec": 60,
                "is_establishing": False, "is_silence": True, "monologue_lines": 1,
                "monologue": [{"speaker": "kai", "line": "Everything except let us rest.", "onset": 31.0, "duration": 2.0}],
            },
        ]
        fixed_character = {
            "name": "Kai",
            "concrete_job": "fixes the fake 'Done!' status the AI overlords report each morning",
            "concrete_bond": "the old woman who keeps a single flame lit by the firepit",
            "concrete_goal_reason": "the flame is the only thing in the slum that isn't a lie",
        }

        report = review_gates.run_review_gates(beats=fixed_beats, format_id="20min", characters=[fixed_character])

        self.assertTrue(report["ok"], report)


if __name__ == "__main__":
    unittest.main()
