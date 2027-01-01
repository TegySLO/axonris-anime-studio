# test_foley_library.py -- AUDIO-ODDELEK-SPEC-2027-01-01.md: "foley/efekti
# knjiznica z licencami". A shot's sfx_cues (06_seiyuu_foley_audio.md)
# may only reference effects that exist in the library AND carry a valid
# license -- an unknown effect_id or an unlicensed entry must never
# silently pass.
import unittest

import foley_library

_LIBRARY = {
    "_comment": "ignored, not a real entry",
    "metal_latch_click": {"name": "metal_latch_click", "license": "CC0"},
    "unlicensed_whoosh": {"name": "unlicensed_whoosh"},
}


class TestValidateFoleyEntry(unittest.TestCase):
    def test_a_fully_specified_entry_has_no_errors(self):
        errors = foley_library.validate_foley_entry("metal_latch_click", {"name": "metal_latch_click", "license": "CC0"})
        self.assertEqual(errors, [])

    def test_missing_name_is_an_error(self):
        errors = foley_library.validate_foley_entry("x", {"license": "CC0"})
        self.assertTrue(any("name" in e for e in errors))

    def test_missing_license_is_an_error(self):
        errors = foley_library.validate_foley_entry("unlicensed_whoosh", {"name": "unlicensed_whoosh"})
        self.assertTrue(any("license" in e for e in errors))


class TestValidateFoleyLibrary(unittest.TestCase):
    def test_skips_underscore_prefixed_keys_and_reports_the_bad_entry(self):
        errors = foley_library.validate_foley_library(_LIBRARY)
        self.assertEqual(len(errors), 1)
        self.assertIn("unlicensed_whoosh", errors[0])


class TestCheckSfxCueHasLicensedSource(unittest.TestCase):
    def test_a_cue_referencing_a_valid_licensed_effect_passes(self):
        cue = {"effect_id": "metal_latch_click", "onset_sec": 1.2}
        self.assertEqual(foley_library.check_sfx_cue_has_licensed_source(cue, _LIBRARY), [])

    def test_a_cue_referencing_an_unknown_effect_id_is_an_error(self):
        cue = {"effect_id": "does_not_exist", "onset_sec": 1.2}
        errors = foley_library.check_sfx_cue_has_licensed_source(cue, _LIBRARY)
        self.assertEqual(len(errors), 1)
        self.assertIn("does_not_exist", errors[0])
        self.assertIn("unknown effect_id", errors[0])

    def test_a_cue_referencing_an_unlicensed_effect_is_an_error(self):
        cue = {"effect_id": "unlicensed_whoosh", "onset_sec": 0.5}
        errors = foley_library.check_sfx_cue_has_licensed_source(cue, _LIBRARY)
        self.assertTrue(any("license" in e for e in errors))


class TestRealFoleyLibraryFile(unittest.TestCase):
    """Guard against the real studio_knowledge/foley_library.json
    breaking (bad JSON, an entry missing a license) the next time
    someone edits it by hand -- same pattern as
    test_character_voice_assignment.py's real-registry-file guard."""

    def test_the_real_library_file_loads_and_every_entry_is_valid(self):
        library = foley_library.load_foley_library("studio_knowledge/foley_library.json")
        self.assertEqual(foley_library.validate_foley_library(library), [])
