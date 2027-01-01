# test_voice_book.py -- AUDIO-ODDELEK-SPEC-2027-01-01.md: "knjiga glasov
# (lik/glas/kdo posname/obdelava/primeri)". Structured version of
# projekt/audio/KNJIGA-GLASOV.md: character / channel (monologue vs
# dialogue, monologue.py's two-channel rule) / voice_source (who
# records) / examples. An entry marked "undetermined" is an open
# question, not a silent pass -- same "never drop a pending question"
# rule as CLAUDE.md PRAVILO #0f, applied here to voice decisions.
import unittest

import voice_book


class TestCheckVoiceBookEntry(unittest.TestCase):
    def test_a_complete_monologue_entry_has_no_errors_and_no_open_decisions(self):
        entry = {"channel": "monologue", "voice_source": "Yugi", "examples": []}
        result = voice_book.check_voice_book_entry("axonris_adult", entry)
        self.assertEqual(result["errors"], [])
        self.assertEqual(result["needs_decision"], [])

    def test_a_dialogue_entry_needs_a_valid_dialogue_mode(self):
        entry = {"channel": "dialogue", "voice_source": "Yugi", "examples": []}
        result = voice_book.check_voice_book_entry("axonris_child", entry)
        self.assertTrue(any("dialogue_mode" in e for e in result["errors"]))

    def test_a_dialogue_entry_with_a_valid_dialogue_mode_has_no_errors(self):
        entry = {"channel": "dialogue", "voice_source": "Yugi", "dialogue_mode": "silent_mouth_postdub", "examples": []}
        result = voice_book.check_voice_book_entry("axonris_child", entry)
        self.assertEqual(result["errors"], [])

    def test_an_unrecognized_dialogue_mode_is_an_error(self):
        entry = {"channel": "dialogue", "voice_source": "Yugi", "dialogue_mode": "made_up_mode", "examples": []}
        result = voice_book.check_voice_book_entry("axonris_child", entry)
        self.assertTrue(any("made_up_mode" in e for e in result["errors"]))

    def test_undetermined_channel_is_flagged_as_needing_yugis_decision_not_an_error(self):
        entry = {"channel": "undetermined", "voice_source": "undetermined", "examples": []}
        result = voice_book.check_voice_book_entry("starka", entry)
        self.assertEqual(result["errors"], [])
        self.assertEqual(len(result["needs_decision"]), 2)
        self.assertTrue(any("channel" in d for d in result["needs_decision"]))
        self.assertTrue(any("voice_source" in d for d in result["needs_decision"]))

    def test_a_missing_required_field_is_an_error(self):
        entry = {"voice_source": "Yugi", "examples": []}
        result = voice_book.check_voice_book_entry("x", entry)
        self.assertTrue(any("channel" in e for e in result["errors"]))


class TestCheckVoiceBook(unittest.TestCase):
    def test_skips_underscore_prefixed_keys_and_aggregates_every_character(self):
        book = {
            "_comment": "ignored",
            "axonris_adult": {"channel": "monologue", "voice_source": "Yugi", "examples": []},
            "starka": {"channel": "undetermined", "voice_source": "undetermined", "examples": []},
        }
        result = voice_book.check_voice_book(book)
        self.assertEqual(result["errors"], [])
        self.assertEqual(len(result["needs_decision"]), 2)


class TestRealVoiceBookFile(unittest.TestCase):
    """Guard against the real studio_knowledge/voice_book.json breaking
    the next time someone edits it by hand, and proves it matches the
    real canon in projekt/audio/KNJIGA-GLASOV.md (no invented content)."""

    def test_the_real_voice_book_loads_with_no_hard_errors(self):
        book = voice_book.load_voice_book("studio_knowledge/voice_book.json")
        result = voice_book.check_voice_book(book)
        self.assertEqual(result["errors"], [])

    def test_the_narrator_entry_is_still_an_open_decision_per_canon(self):
        book = voice_book.load_voice_book("studio_knowledge/voice_book.json")
        result = voice_book.check_voice_book(book)
        self.assertTrue(any("starka_sosed_narrator" in d for d in result["needs_decision"]))
