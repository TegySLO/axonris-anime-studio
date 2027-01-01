# test_license_check.py -- AUDIO-ODDELEK-SPEC-2027-01-01.md: "foley/efekti
# knjiznica z licencami" and "glasba motiv hladen/topel" both need the
# same underlying guarantee -- no asset ships without a recorded, open/
# cleared license, and a CC BY asset carries the attribution text CC BY
# requires. Shared here so foley_library.py and music_library.py don't
# each reimplement it.
import unittest

import license_check


class TestValidateLicense(unittest.TestCase):
    def test_a_missing_license_field_is_an_error(self):
        errors = license_check.validate_license({"name": "door_creak"})
        self.assertEqual(len(errors), 1)
        self.assertIn("door_creak", errors[0])
        self.assertIn("no license", errors[0])

    def test_an_empty_license_string_is_an_error(self):
        errors = license_check.validate_license({"name": "door_creak", "license": "  "})
        self.assertEqual(len(errors), 1)

    def test_cc0_is_accepted_with_no_attribution_required(self):
        errors = license_check.validate_license({"name": "door_creak", "license": "CC0"})
        self.assertEqual(errors, [])

    def test_royalty_free_is_accepted(self):
        errors = license_check.validate_license({"name": "door_creak", "license": "royalty_free"})
        self.assertEqual(errors, [])

    def test_original_is_accepted(self):
        errors = license_check.validate_license({"name": "door_creak", "license": "original"})
        self.assertEqual(errors, [])

    def test_an_unrecognized_license_string_is_an_error(self):
        errors = license_check.validate_license({"name": "door_creak", "license": "all rights reserved"})
        self.assertEqual(len(errors), 1)
        self.assertIn("not a recognized", errors[0])

    def test_cc_by_with_attribution_text_is_accepted(self):
        errors = license_check.validate_license({
            "name": "Meditation Impromptu 02",
            "license": "CC BY 3.0",
            "attribution": "Kevin MacLeod, incompetech.com",
        })
        self.assertEqual(errors, [])

    def test_cc_by_without_attribution_text_is_an_error(self):
        errors = license_check.validate_license({"name": "Meditation Impromptu 02", "license": "CC BY 3.0"})
        self.assertEqual(len(errors), 1)
        self.assertIn("attribution", errors[0])
