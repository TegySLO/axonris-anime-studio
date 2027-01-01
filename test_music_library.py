# test_music_library.py -- AUDIO-ODDELEK-SPEC-2027-01-01.md: "glasba
# motiv hladen/topel" -- every music track needs a recorded license
# (license_check.py, same rule as foley) AND a motif tag in {hladen
# (cold), topel (warm)} so a scene can be matched to the right world
# state (KNJIGA-GLASOV.md: "hladen svet" for the current canon track).
import unittest

import music_library

_LIBRARY = {
    "_comment": "ignored, not a real entry",
    "meditation_impromptu_02": {
        "title": "Meditation Impromptu 02",
        "author": "Kevin MacLeod",
        "license": "CC BY 3.0",
        "attribution": "Kevin MacLeod, incompetech.com",
        "motif": "hladen",
    },
    "unlicensed_warm_track": {
        "title": "Unlicensed Warm Track",
        "author": "?",
        "motif": "topel",
    },
}


class TestValidateMusicEntry(unittest.TestCase):
    def test_a_fully_specified_entry_has_no_errors(self):
        errors = music_library.validate_music_entry("meditation_impromptu_02", _LIBRARY["meditation_impromptu_02"])
        self.assertEqual(errors, [])

    def test_missing_license_is_an_error(self):
        errors = music_library.validate_music_entry("unlicensed_warm_track", _LIBRARY["unlicensed_warm_track"])
        self.assertTrue(any("license" in e for e in errors))

    def test_an_invalid_motif_value_is_an_error(self):
        entry = {"title": "X", "author": "Y", "license": "CC0", "motif": "neutral"}
        errors = music_library.validate_music_entry("x", entry)
        self.assertTrue(any("motif" in e for e in errors))

    def test_a_missing_motif_is_an_error(self):
        entry = {"title": "X", "author": "Y", "license": "CC0"}
        errors = music_library.validate_music_entry("x", entry)
        self.assertTrue(any("motif" in e for e in errors))


class TestValidateMusicLibrary(unittest.TestCase):
    def test_skips_underscore_prefixed_keys_and_reports_the_bad_entry(self):
        errors = music_library.validate_music_library(_LIBRARY)
        self.assertEqual(len(errors), 1)
        self.assertIn("Unlicensed Warm Track", errors[0])


class TestPickMotif(unittest.TestCase):
    def test_returns_only_tracks_matching_the_requested_motif(self):
        self.assertEqual(music_library.pick_motif_for_world_state("hladen", _LIBRARY), ["meditation_impromptu_02"])

    def test_no_match_returns_empty_list(self):
        self.assertEqual(music_library.pick_motif_for_world_state("neutral", _LIBRARY), [])


class TestRealMusicLibraryFile(unittest.TestCase):
    """Guard against the real studio_knowledge/music_library.json
    breaking (bad JSON, a missing motif/license) the next time someone
    edits it by hand."""

    def test_the_real_library_file_loads_and_every_entry_is_valid(self):
        library = music_library.load_music_library("studio_knowledge/music_library.json")
        self.assertEqual(music_library.validate_music_library(library), [])
        self.assertIn("hladen", [e["motif"] for k, e in library.items() if not k.startswith("_")])
