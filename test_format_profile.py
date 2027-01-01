import unittest

import format_profile


class TestFormatProfiles(unittest.TestCase):
    def test_short_format_has_no_establishing_and_a_2s_hook(self):
        p = format_profile.get_format_profile("short")
        self.assertFalse(p["establishing_required"])
        self.assertEqual(p["hook_seconds"], 2)

    def test_20min_format_requires_establishing_and_has_a_slow_start_window(self):
        p = format_profile.get_format_profile("20min")
        self.assertTrue(p["establishing_required"])
        self.assertEqual(p["slow_start_seconds"], 360)
        self.assertEqual(p["max_monologue_lines_per_beat"], 1)

    def test_5min_format_has_a_short_establishing(self):
        p = format_profile.get_format_profile("5min")
        self.assertTrue(p["establishing_required"])
        self.assertIsNone(p["slow_start_seconds"])

    def test_shot_count_ranges_match_the_report(self):
        self.assertEqual(format_profile.get_format_profile("short")["shot_count_range"], (8, 15))
        self.assertEqual(format_profile.get_format_profile("5min")["shot_count_range"], (70, 100))
        self.assertEqual(format_profile.get_format_profile("20min")["shot_count_range"], (300, 400))

    def test_unknown_format_raises(self):
        with self.assertRaises(KeyError):
            format_profile.get_format_profile("nonexistent")


if __name__ == "__main__":
    unittest.main()
