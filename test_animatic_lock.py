# test_animatic_lock.py -- GLOBOKA-ANALIZA section 5+11, acceptance test 4:
# "Animatic timeline matches measured audio; no silent tail."
import unittest

import animatic_lock


class TestAnimaticMatchesAudio(unittest.TestCase):
    def test_matching_durations_pass(self):
        self.assertEqual(animatic_lock.check_animatic_matches_audio(30.0, 30.02), [])

    def test_a_silent_tail_is_rejected(self):
        # video runs longer than the measured audio -- a silent tail at the end.
        errors = animatic_lock.check_animatic_matches_audio(30.0, 24.0)
        self.assertTrue(errors)
        self.assertIn("tail", errors[0])

    def test_audio_longer_than_video_is_also_rejected(self):
        errors = animatic_lock.check_animatic_matches_audio(20.0, 26.0)
        self.assertTrue(errors)

    def test_small_rounding_difference_within_tolerance_passes(self):
        self.assertEqual(animatic_lock.check_animatic_matches_audio(30.0, 30.04, tolerance_sec=0.05), [])

    def test_beat_duration_must_come_from_measured_audio_not_a_metronome(self):
        beats = [
            {"beat_id": "b01", "duration_sec": 4.0, "measured_audio_sec": 3.2},
            {"beat_id": "b02", "duration_sec": 4.0, "measured_audio_sec": 4.0},
            {"beat_id": "b03", "duration_sec": 4.0, "measured_audio_sec": 2.9},
        ]
        errors = animatic_lock.check_beat_durations_against_measured_audio(beats)
        self.assertEqual(len(errors), 2)


if __name__ == "__main__":
    unittest.main()
