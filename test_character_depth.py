# test_character_depth.py -- VODENJE-UPORABNIKA-VRATA-PREGLEDA-2027-01-01.md
# gate 2: "konkretno delo/navada, konkretna vez ali izguba, konkreten razlog
# za cilj. Generičen lik = FAIL." Checked structurally (fields present and
# non-empty), not by judging prose quality -- same style as every other
# validator in this repo.
import unittest

import character_depth


class TestCharacterDepth(unittest.TestCase):
    def test_a_character_missing_all_three_fields_is_generic(self):
        errors = character_depth.check_character_depth({"name": "Kai"})
        self.assertEqual(len(errors), 3)

    def test_a_character_with_all_three_fields_passes(self):
        character = {
            "name": "Kai",
            "concrete_job": "fixes the fake 'Done!' status the AI overlords report each morning",
            "concrete_bond": "the old woman who keeps a single flame lit by the firepit",
            "concrete_goal_reason": "the flame is the only thing in the slum that isn't a lie",
        }
        self.assertEqual(character_depth.check_character_depth(character), [])

    def test_an_empty_string_field_is_still_a_failure(self):
        character = {"concrete_job": "", "concrete_bond": "real", "concrete_goal_reason": "real"}
        errors = character_depth.check_character_depth(character)
        self.assertEqual(len(errors), 1)
        self.assertIn("concrete_job", errors[0])


if __name__ == "__main__":
    unittest.main()
