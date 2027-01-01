import unittest

import reference_pack


class TestReferenceDensity(unittest.TestCase):
    def test_short_block_needs_1_to_2_references(self):
        self.assertEqual(reference_pack.required_reference_count(3.0), (1, 2))
        self.assertEqual(reference_pack.required_reference_count(5.0), (1, 2))

    def test_10s_block_needs_exactly_3_references(self):
        self.assertEqual(reference_pack.required_reference_count(10.0), (3, 3))

    def test_block_over_10s_is_rejected_must_be_split(self):
        with self.assertRaises(ValueError):
            reference_pack.required_reference_count(12.0)

    def test_block_with_too_few_references_is_rejected(self):
        block = {"duration_sec": 10.0, "reference_pack": [{"role": "start"}, {"role": "end"}]}
        errors = reference_pack.validate_reference_pack(block)
        self.assertTrue(errors)

    def test_block_over_5s_without_start_and_end_roles_is_rejected(self):
        block = {"duration_sec": 10.0, "reference_pack": [{"role": "character"}, {"role": "location"}, {"role": "prop"}]}
        errors = reference_pack.validate_reference_pack(block)
        self.assertTrue(any("START" in e for e in errors))

    def test_well_formed_10s_block_passes(self):
        block = {
            "duration_sec": 10.0,
            "reference_pack": [{"role": "start"}, {"role": "mid"}, {"role": "end"}],
        }
        self.assertEqual(reference_pack.validate_reference_pack(block), [])

    def test_block_over_10s_is_flagged_not_silently_rejected_count_check(self):
        block = {"duration_sec": 15.0, "reference_pack": []}
        errors = reference_pack.validate_reference_pack(block)
        self.assertTrue(errors)
        self.assertIn("split", errors[0])

    def test_validate_reference_pack_reports_a_missing_duration_instead_of_raising(self):
        # POST-SYNC-STORY-AUDIT.md F3: validators must return errors, never
        # raise -- a malformed shot with no duration_sec crashed preflight
        # for the whole episode instead of being reported like any other bad shot.
        errors = reference_pack.validate_reference_pack({"reference_pack": []})
        self.assertTrue(errors)
        self.assertIn("duration_sec", errors[0])

    def test_shot_ready_for_generation_reports_a_missing_duration_instead_of_raising(self):
        shot = {
            "shot_id": "sh01", "episode_id": "ep01", "sequence_id": "seq01",
            "scene_id": "sc01", "beat_id": "b01", "reference_pack": [],
        }
        errors = reference_pack.validate_shot_ready_for_generation(shot)
        self.assertTrue(errors)

    def test_shot_ready_for_generation_passes_when_both_present(self):
        shot = {
            "shot_id": "sh01", "episode_id": "ep01", "sequence_id": "seq01",
            "scene_id": "sc01", "beat_id": "b01", "duration_sec": 3.0,
            "reference_pack": [{"role": "start"}],
        }
        self.assertEqual(reference_pack.validate_shot_ready_for_generation(shot), [])

    def test_shot_ready_for_generation_requires_both_position_and_references(self):
        shot = {"shot_id": "sh01", "duration_sec": 3.0, "reference_pack": [{"role": "start"}]}
        errors = reference_pack.validate_shot_ready_for_generation(shot)
        self.assertTrue(any("episode_id" in e for e in errors))


class TestShotComplexity(unittest.TestCase):
    # GENERIRANJE-OMEJITVE-ORODIJ-2027-01-01.md: "Validator mora steti
    # kompleksnost (likov, hitrost, plasti) ne samo dolzino. Kompleksen/
    # hiter/vecplasten kader: vec referenc ... 5+ slik ali razdeli blok."

    def test_a_normal_single_character_shot_uses_the_plain_duration_rule(self):
        lo, hi = reference_pack.required_reference_count(10.0, character_count=1, movement_speed="normal", layer_count=1)
        self.assertEqual((lo, hi), (3, 3))

    def test_many_characters_makes_a_shot_complex_and_needs_5_or_more_refs(self):
        lo, hi = reference_pack.required_reference_count(5.0, character_count=3, movement_speed="normal", layer_count=1)
        self.assertGreaterEqual(lo, 5)

    def test_fast_movement_makes_a_shot_complex_even_if_short(self):
        lo, hi = reference_pack.required_reference_count(3.0, character_count=1, movement_speed="fast", layer_count=1)
        self.assertGreaterEqual(lo, 5)

    def test_multiple_layers_makes_a_shot_complex(self):
        lo, hi = reference_pack.required_reference_count(5.0, character_count=1, movement_speed="normal", layer_count=3)
        self.assertGreaterEqual(lo, 5)

    def test_is_complex_shot_reports_true_for_any_one_factor(self):
        self.assertTrue(reference_pack.is_complex_shot(character_count=3, movement_speed="normal", layer_count=1))
        self.assertTrue(reference_pack.is_complex_shot(character_count=1, movement_speed="fast", layer_count=1))
        self.assertTrue(reference_pack.is_complex_shot(character_count=1, movement_speed="normal", layer_count=3))
        self.assertFalse(reference_pack.is_complex_shot(character_count=1, movement_speed="normal", layer_count=1))

    def test_a_complex_block_with_too_few_references_is_rejected(self):
        block = {
            "duration_sec": 5.0, "character_count": 3, "movement_speed": "fast", "layer_count": 1,
            "reference_pack": [{"role": "start"}, {"role": "end"}],
        }
        errors = reference_pack.validate_reference_pack(block)
        self.assertTrue(errors)

    def test_a_complex_block_with_separate_references_per_role_type_passes(self):
        block = {
            "duration_sec": 5.0, "character_count": 2, "movement_speed": "fast", "layer_count": 1,
            "reference_pack": [
                {"role": "start"}, {"role": "end"}, {"role": "character"}, {"role": "location"}, {"role": "style"},
            ],
        }
        self.assertEqual(reference_pack.validate_reference_pack(block), [])

    def test_check_shot_complexity_recommends_a_split_when_refs_cannot_cover_it(self):
        shot = {"shot_id": "sh09", "character_count": 4, "movement_speed": "fast", "layer_count": 3}
        warnings = reference_pack.check_shot_complexity(shot)
        self.assertTrue(warnings)
        self.assertIn("split", warnings[0])


if __name__ == "__main__":
    unittest.main()
