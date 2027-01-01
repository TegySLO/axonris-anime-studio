import unittest

import format_profile
import monologue


class TestMonologueBudget(unittest.TestCase):
    def test_beat_within_budget_passes(self):
        beat = {"beat_id": "b01", "monologue": [{"speaker": "kai", "line": "...", "emotion": "utrujenost", "onset": 1.0, "duration": 2.0}]}
        p = format_profile.get_format_profile("20min")
        self.assertEqual(monologue.check_monologue_budget(beat, p), [])

    def test_beat_over_budget_is_rejected(self):
        beat = {
            "beat_id": "b01",
            "monologue": [
                {"speaker": "kai", "line": "a", "emotion": "x", "onset": 0.0, "duration": 1.0},
                {"speaker": "kai", "line": "b", "emotion": "x", "onset": 2.0, "duration": 1.0},
            ],
        }
        p = format_profile.get_format_profile("20min")
        errors = monologue.check_monologue_budget(beat, p)
        self.assertTrue(errors)
        self.assertIn("b01", errors[0])

    def test_short_format_allows_zero_monologue_lines(self):
        beat = {"beat_id": "b01", "monologue": []}
        p = format_profile.get_format_profile("short")
        self.assertEqual(monologue.check_monologue_budget(beat, p), [])

    def test_monologue_line_missing_onset_or_duration_is_an_error(self):
        beat = {"beat_id": "b01", "monologue": [{"speaker": "kai", "line": "x", "emotion": "y"}]}
        p = format_profile.get_format_profile("20min")
        errors = monologue.check_monologue_budget(beat, p)
        self.assertTrue(any("onset" in e or "duration" in e for e in errors))

    def test_exposition_lexicon_flags_a_verbalized_world_rule(self):
        warnings = monologue.check_exposition_lexicon("Let me explain how this world works.")
        self.assertTrue(warnings)

    def test_exposition_lexicon_leaves_an_ordinary_line_alone(self):
        self.assertEqual(monologue.check_exposition_lexicon("This isn't my build."), [])

    def test_dialogue_and_monologue_are_kept_as_two_separate_fields(self):
        shot = {"dialogue": [{"speaker": "starka", "line": "Ne štej mojega ognja, fant."}], "monologue": [{"speaker": "kai", "line": "..."}]}
        self.assertTrue(monologue.has_both_channels(shot))


if __name__ == "__main__":
    unittest.main()
