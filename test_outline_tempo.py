# test_outline_tempo.py -- GLOBOKA-ANALIZA acceptance test 1:
# "programer umre ob 3:14, zbudi se kot decek" -- for 20min format the
# outline's first 6 minutes must contain establishing + everyday life +
# silence, max 1 monologue line/beat; for short format the same idea must
# collapse to a hook within 2s with NO establishing beat at all.
import unittest

import outline_tempo


def _slow_start_20min_outline():
    return [
        {"beat_id": "b01", "start_sec": 0, "end_sec": 30, "is_establishing": True, "is_silence": False, "monologue_lines": 1},
        {"beat_id": "b02", "start_sec": 30, "end_sec": 60, "is_establishing": False, "is_silence": True, "monologue_lines": 0},
        {"beat_id": "b03", "start_sec": 60, "end_sec": 90, "is_establishing": False, "is_silence": False, "monologue_lines": 1},
        {"beat_id": "b04", "start_sec": 300, "end_sec": 340, "is_establishing": False, "is_silence": False, "monologue_lines": 1},
    ]


def _rushed_20min_outline_no_establishing_no_silence():
    return [
        {"beat_id": "b01", "start_sec": 0, "end_sec": 10, "is_establishing": False, "is_silence": False, "monologue_lines": 1},
        {"beat_id": "b02", "start_sec": 10, "end_sec": 20, "is_establishing": False, "is_silence": False, "monologue_lines": 1},
    ]


def _hook_short_outline():
    return [
        {"beat_id": "b01", "start_sec": 0, "end_sec": 2, "is_establishing": False, "is_silence": False, "monologue_lines": 0},
        {"beat_id": "b02", "start_sec": 2, "end_sec": 8, "is_establishing": False, "is_silence": False, "monologue_lines": 0},
    ]


class TestOutlineTempoAgainstFormat(unittest.TestCase):
    def test_slow_start_20min_outline_passes(self):
        self.assertEqual(outline_tempo.validate_outline_against_format(_slow_start_20min_outline(), "20min"), [])

    def test_rushed_20min_outline_is_rejected_missing_establishing_and_silence(self):
        errors = outline_tempo.validate_outline_against_format(_rushed_20min_outline_no_establishing_no_silence(), "20min")
        self.assertTrue(any("establishing" in e for e in errors))
        self.assertTrue(any("silence" in e for e in errors))

    def test_short_format_hook_outline_passes(self):
        self.assertEqual(outline_tempo.validate_outline_against_format(_hook_short_outline(), "short"), [])

    def test_short_format_rejects_an_establishing_beat(self):
        beats = [{"beat_id": "b01", "start_sec": 0, "end_sec": 2, "is_establishing": True, "is_silence": False, "monologue_lines": 0}]
        errors = outline_tempo.validate_outline_against_format(beats, "short")
        self.assertTrue(any("establishing" in e for e in errors))

    def test_short_format_rejects_a_hook_later_than_2_seconds(self):
        beats = [{"beat_id": "b01", "start_sec": 0, "end_sec": 5, "is_establishing": False, "is_silence": False, "monologue_lines": 0}]
        errors = outline_tempo.validate_outline_against_format(beats, "short")
        self.assertTrue(any("hook" in e for e in errors))

    def test_20min_outline_rejects_a_beat_over_the_monologue_budget(self):
        beats = _slow_start_20min_outline()
        beats[0]["monologue_lines"] = 2
        errors = outline_tempo.validate_outline_against_format(beats, "20min")
        self.assertTrue(any("monologue" in e for e in errors))


if __name__ == "__main__":
    unittest.main()
