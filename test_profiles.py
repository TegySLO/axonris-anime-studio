# test_profiles.py -- confirms user_profile.json/project_profile.json
# (Yugi's 2027-01-01 decision: profiles live as JSON data in this repo)
# parse and carry the fields FORMAT-IN-OSEBNOST-PROFILI-2027-01-01.md and
# STUDIO-IDEOLOGIJA-PERSENE-EKIPE-2027-01-01.md actually name.
import json
import unittest


class TestUserProfile(unittest.TestCase):
    def test_parses_and_has_taste_influences_and_anti_patterns(self):
        with open("user_profile.json", encoding="utf-8") as f:
            profile = json.load(f)
        self.assertIn("taste", profile)
        self.assertIn("Frieren", profile["influences"])
        self.assertTrue(profile["anti_patterns"])


class TestProjectProfile(unittest.TestCase):
    def test_parses_and_has_genre_color_law_and_reading_direction(self):
        with open("project_profile.json", encoding="utf-8") as f:
            profile = json.load(f)
        self.assertEqual(profile["name"], "AXONRIS")
        self.assertIn("#ff8a3d", profile["color_law"])
        self.assertEqual(profile["reading_direction"], "levo proti desno")


if __name__ == "__main__":
    unittest.main()
