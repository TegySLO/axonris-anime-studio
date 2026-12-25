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


if __name__ == "__main__":
    unittest.main()
