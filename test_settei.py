# test_settei.py -- TDD for the Visual Anchor String format check
# (studio_knowledge/02_settei_character_rules.md: 60-100 words, hex color
# codes not color-name words, reused verbatim in every prompt).
import unittest
import settei

_VALID_ANCHOR = (
    "Axonris: tall broad-shouldered forge-smith silhouette, close-cropped "
    "dark hair streaked with ash-grey, amber eyes with a faint ember glow "
    "at the pupil, wears a cracked obsidian chest-plate trimmed in #ff8a3d "
    "molten-orange piping over a deep #15100c under-robe, left gauntlet "
    "fused permanently to his forearm and etched with faint glowing runes "
    "that pulse in time with his heartbeat, a long scorched trailing coat "
    "hem that drags slightly behind him when he walks through the forge "
    "chamber at a measured, deliberate pace, never rushed, always watching."
)


class TestValidateVisualAnchorString(unittest.TestCase):
    def test_a_valid_60_to_100_word_anchor_has_no_errors(self):
        self.assertEqual(settei.validate_visual_anchor_string(_VALID_ANCHOR), [])

    def test_empty_string_is_an_error(self):
        errors = settei.validate_visual_anchor_string("")
        self.assertTrue(any("word" in e.lower() for e in errors))

    def test_too_short_is_an_error(self):
        errors = settei.validate_visual_anchor_string("Axonris: a tall man in a coat.")
        self.assertTrue(any("word" in e.lower() for e in errors))

    def test_too_long_is_an_error(self):
        errors = settei.validate_visual_anchor_string(_VALID_ANCHOR + " " + "extra " * 60)
        self.assertTrue(any("word" in e.lower() for e in errors))

    def test_malformed_hex_code_is_an_error(self):
        broken = _VALID_ANCHOR.replace("#ff8a3d", "#ff8a3")
        errors = settei.validate_visual_anchor_string(broken)
        self.assertTrue(any("hex" in e.lower() for e in errors))

    def test_well_formed_hex_codes_are_not_flagged(self):
        errors = settei.validate_visual_anchor_string(_VALID_ANCHOR)
        self.assertFalse(any("hex" in e.lower() for e in errors))


_SAMPLE_SHOT_PROMPT = (
    "[CAMERA & LENS] close-up 85mm dolly-in from left\n"
    "[SUBJECT & SCREEN AXIS] Subject on screen left, facing right.\n"
    "[SINGLE ACTION TRAJECTORY] anticipation - leans back then coughs sharply\n"
    "[SECONDARY PHYSICS] shirt ripples, hair shifts, dust swirls\n"
    "[LIGHTING & PALETTE] warm amber lamp key light, cool dim monitor glow\n"
    "[ENVIRONMENT LOCK] Cluttered home office, 3 a.m., dim lamp light\n"
    "[STABILITY CONSTRAINTS] consistent proportions, clean linework, no text UI"
)


class TestBuildCharacterSheetPrompt(unittest.TestCase):
    def test_wraps_visual_anchor_in_neutral_turnaround_framing(self):
        prompt = settei.build_character_sheet_prompt(_VALID_ANCHOR)
        self.assertIn(_VALID_ANCHOR.strip(), prompt)
        self.assertIn("neutral", prompt.lower())
        self.assertIn("turnaround", prompt.lower())
        self.assertNotIn("[CAMERA", prompt)

    def test_empty_visual_anchor_is_an_error(self):
        with self.assertRaises(ValueError):
            settei.build_character_sheet_prompt("")

    def test_carries_the_shared_art_style_lock(self):
        # Blaz's director-review question: is the drawing style actually
        # carried consistently between separate image calls (character
        # sheet, environment sheet, every shot)? Before this, each builder
        # worded "anime style" slightly differently on its own -- no single
        # literal phrase was shared, so nothing guaranteed the 3 separate
        # Krea calls agree on style.
        self.assertIn(settei.ART_STYLE_LOCK, settei.build_character_sheet_prompt(_VALID_ANCHOR))


class TestBuildEnvironmentSheetPrompt(unittest.TestCase):
    def test_wraps_scene_location_in_empty_establishing_plate_framing(self):
        scene = {"scene_id": "sc01", "location": "Cluttered home office, 3 a.m., dim lamp light"}
        prompt = settei.build_environment_sheet_prompt(scene)
        self.assertIn(scene["location"], prompt)
        self.assertIn("no characters", prompt.lower())

    def test_missing_location_is_an_error(self):
        with self.assertRaises(ValueError):
            settei.build_environment_sheet_prompt({"scene_id": "sc01"})

    def test_carries_the_shared_art_style_lock(self):
        scene = {"scene_id": "sc01", "location": "a muddy alley"}
        self.assertIn(settei.ART_STYLE_LOCK, settei.build_environment_sheet_prompt(scene))


class TestExtractImagePrompt(unittest.TestCase):
    def test_drops_motion_only_slots_keeps_static_slots(self):
        image_prompt = settei.extract_image_prompt({"prompt": _SAMPLE_SHOT_PROMPT})
        self.assertIn("[CAMERA & LENS]", image_prompt)
        self.assertIn("[ENVIRONMENT LOCK]", image_prompt)
        self.assertIn("[STABILITY CONSTRAINTS]", image_prompt)
        self.assertNotIn("[SINGLE ACTION TRAJECTORY]", image_prompt)
        self.assertNotIn("[SECONDARY PHYSICS]", image_prompt)

    def test_carries_the_shared_art_style_lock(self):
        image_prompt = settei.extract_image_prompt({"prompt": _SAMPLE_SHOT_PROMPT})
        self.assertIn(settei.ART_STYLE_LOCK, image_prompt)

    def test_empty_prompt_yields_empty_image_prompt(self):
        self.assertEqual(settei.extract_image_prompt({}), "")

    def test_normal_condition_adds_nothing_extra(self):
        # G-1254 / Blaz's own feedback: keep prompts short -- the common
        # case (condition == "normal") must not grow the prompt at all.
        with_condition = settei.extract_image_prompt({"prompt": _SAMPLE_SHOT_PROMPT, "condition": "normal"})
        without = settei.extract_image_prompt({"prompt": _SAMPLE_SHOT_PROMPT})
        self.assertEqual(with_condition, without)

    def test_non_normal_condition_adds_one_short_color_line(self):
        image_prompt = settei.extract_image_prompt({
            "prompt": _SAMPLE_SHOT_PROMPT, "condition": "night",
            "color_delta": "-15% saturation, cooler blue rim light",
        })
        self.assertIn("[COLOR CONDITION] night: -15% saturation, cooler blue rim light", image_prompt)


class TestValidateImagePrompt(unittest.TestCase):
    def test_complete_static_prompt_has_no_errors(self):
        image_prompt = settei.extract_image_prompt({"prompt": _SAMPLE_SHOT_PROMPT})
        self.assertEqual(settei.validate_image_prompt(image_prompt), [])

    def test_missing_environment_lock_is_an_error(self):
        broken = settei.extract_image_prompt({"prompt": _SAMPLE_SHOT_PROMPT}).replace(
            "[ENVIRONMENT LOCK] Cluttered home office, 3 a.m., dim lamp light", ""
        )
        errors = settei.validate_image_prompt(broken)
        self.assertTrue(any("ENVIRONMENT LOCK" in e for e in errors))

    def test_motion_only_slots_are_not_required(self):
        image_prompt = settei.extract_image_prompt({"prompt": _SAMPLE_SHOT_PROMPT})
        errors = settei.validate_image_prompt(image_prompt)
        self.assertFalse(any("TRAJECTORY" in e or "PHYSICS" in e for e in errors))


class TestDetermineRefMode(unittest.TestCase):
    def test_frame_chain_without_axis_reset_is_carryover(self):
        shot = {"continuity_mode": "FRAME_CHAIN_FROM_PREVIOUS", "axis_reset_neutral_shot": False}
        self.assertEqual(settei.determine_ref_mode(shot), "carryover_prev_last")

    def test_frame_chain_with_axis_reset_is_full_keyframe(self):
        shot = {"continuity_mode": "FRAME_CHAIN_FROM_PREVIOUS", "axis_reset_neutral_shot": True}
        self.assertEqual(settei.determine_ref_mode(shot), "full_keyframe")

    def test_new_scene_is_full_keyframe(self):
        shot = {"continuity_mode": "NEW_SCENE"}
        self.assertEqual(settei.determine_ref_mode(shot), "full_keyframe")

    def test_match_on_action_is_full_keyframe(self):
        shot = {"continuity_mode": "MATCH_ON_ACTION"}
        self.assertEqual(settei.determine_ref_mode(shot), "full_keyframe")


class TestAssignImageRefs(unittest.TestCase):
    def test_assigns_image_prompt_and_ref_mode_per_shot_and_env_ref_per_scene(self):
        scenes = [{"scene_id": "sc01", "location": "Cluttered home office, 3 a.m."}]
        shots_by_scene = {
            "sc01": [
                {"shot_id": "sc01_sh01", "prompt": _SAMPLE_SHOT_PROMPT,
                 "continuity_mode": "NEW_SCENE", "is_avant": True},
                {"shot_id": "sc01_sh02", "prompt": _SAMPLE_SHOT_PROMPT,
                 "continuity_mode": "FRAME_CHAIN_FROM_PREVIOUS", "axis_reset_neutral_shot": False,
                 "is_avant": False},
            ]
        }
        settei.assign_image_refs(scenes, shots_by_scene)

        self.assertIn("Cluttered home office", scenes[0]["environment_ref_prompt"])

        sh01 = shots_by_scene["sc01"][0]
        self.assertIn("[ENVIRONMENT LOCK]", sh01["image_prompt"])
        self.assertEqual(sh01["ref_mode"], "full_keyframe")
        self.assertFalse(sh01["needs_character_ref"])  # avant: different identity, no anchor sheet

        sh02 = shots_by_scene["sc01"][1]
        self.assertEqual(sh02["ref_mode"], "carryover_prev_last")
        self.assertTrue(sh02["needs_character_ref"])


if __name__ == "__main__":
    unittest.main()
