# test_character_voice_assignment.py -- TDD for per-character TTS voice
# assignment (consistent voice_id per character across the whole episode),
# emotion-directed generation (not generic), and the shot speaker-complexity
# check (when a shot has too many distinct speakers for one frame, split
# into more shots instead of cramming). Grounded in real Higgsfield model
# limits read via models_explore(type='audio') on 2026-12-27: elevenlabs_v4
# allows up to 10 voices and 10,000 chars total per call; elevenlabs_v4_turbo
# allows only ONE voice per call; qwen_audio_tts is the only audio model with
# a real free-text emotion/style `instruction` field.
import unittest

import character_voice_assignment as cva
import shot_spec

_REGISTRY = {
    "CharacterA": {"voice_type": "preset", "voice_id": "voice-a-id"},
    "CharacterB": {"voice_type": "preset", "voice_id": "voice-b-id"},
}


class TestRealVoiceRegistryFile(unittest.TestCase):
    """The actual studio_knowledge/character_voices.json this project
    uses -- not a test fixture. A guard against the file silently
    breaking (bad JSON, a character missing voice_type/voice_id) the
    next time someone edits it by hand."""

    def test_the_real_registry_file_loads_and_every_character_has_a_voice(self):
        registry = cva.load_voice_registry("studio_knowledge/character_voices.json")
        characters = {k: v for k, v in registry.items() if not k.startswith("_")}
        self.assertGreaterEqual(len(characters), 1)
        for name, voice in characters.items():
            self.assertIn("voice_type", voice, msg=name)
            self.assertIn("voice_id", voice, msg=name)
            self.assertIn(voice["voice_type"], ("preset", "element"), msg=name)


class TestResolveDialogueVoices(unittest.TestCase):
    def test_a_known_speaker_gets_its_registered_voice_attached(self):
        dialogue = [{"speaker": "CharacterA", "line": "One more commit.", "emotion": "tired, bitter"}]
        resolved, errors = cva.resolve_dialogue_voices(dialogue, _REGISTRY)
        self.assertEqual(errors, [])
        self.assertEqual(resolved[0]["voice_type"], "preset")
        self.assertEqual(resolved[0]["voice_id"], "voice-a-id")
        self.assertEqual(resolved[0]["line"], "One more commit.")

    def test_an_unregistered_speaker_is_a_real_error_not_a_silent_guess(self):
        dialogue = [{"speaker": "Random Bystander", "line": "Hey!", "emotion": "surprised, loud"}]
        resolved, errors = cva.resolve_dialogue_voices(dialogue, _REGISTRY)
        self.assertEqual(resolved, [])
        self.assertEqual(len(errors), 1)
        self.assertIn("Random Bystander", errors[0])

    def test_an_on_screen_text_entry_needs_no_registered_voice(self):
        dialogue = [{"speaker": "Terminal", "line": "Build failed: 1 error.", "channel": "on_screen_text"}]
        resolved, errors = cva.resolve_dialogue_voices(dialogue, _REGISTRY)
        self.assertEqual(errors, [])
        self.assertEqual(resolved[0]["line"], "Build failed: 1 error.")
        self.assertNotIn("voice_id", resolved[0])

    def test_two_different_known_speakers_each_get_their_own_voice(self):
        dialogue = [
            {"speaker": "CharacterA", "line": "Hello.", "emotion": "tired, flat"},
            {"speaker": "CharacterB", "line": "Oh dear.", "emotion": "worried, soft"},
        ]
        resolved, errors = cva.resolve_dialogue_voices(dialogue, _REGISTRY)
        self.assertEqual(errors, [])
        self.assertEqual(resolved[0]["voice_id"], "voice-a-id")
        self.assertEqual(resolved[1]["voice_id"], "voice-b-id")


class TestValidateEmotionPresent(unittest.TestCase):
    def test_a_real_multi_word_emotion_note_passes(self):
        dialogue = [{"speaker": "CharacterA", "line": "x", "emotion": "exhausted, bitter, almost laughing at himself"}]
        self.assertEqual(cva.validate_emotion_present(dialogue), [])

    def test_a_missing_emotion_field_is_flagged(self):
        dialogue = [{"speaker": "CharacterA", "line": "x"}]
        errors = cva.validate_emotion_present(dialogue)
        self.assertEqual(len(errors), 1)

    def test_a_single_generic_word_is_flagged(self):
        # 2026-12-27: Blaz explicitly asked that emotion notes not be
        # generic -- a bare "happy"/"sad" placeholder is exactly that.
        dialogue = [{"speaker": "CharacterA", "line": "x", "emotion": "happy"}]
        errors = cva.validate_emotion_present(dialogue)
        self.assertEqual(len(errors), 1)


class TestCheckShotSpeakerComplexity(unittest.TestCase):
    def test_a_shot_with_one_speaker_is_not_flagged(self):
        shots = [{"shot_id": "s1", "dialogue": [{"speaker": "CharacterA", "line": "x"}]}]
        self.assertEqual(cva.check_shot_speaker_complexity(shots), [])

    def test_a_shot_with_two_speakers_is_not_flagged_by_default(self):
        shots = [{"shot_id": "s1", "dialogue": [
            {"speaker": "CharacterA", "line": "x"}, {"speaker": "CharacterB", "line": "y"},
        ]}]
        self.assertEqual(cva.check_shot_speaker_complexity(shots), [])

    def test_a_shot_with_three_speakers_is_flagged_as_too_complex(self):
        shots = [{"shot_id": "s1", "dialogue": [
            {"speaker": "CharacterA", "line": "x"},
            {"speaker": "CharacterB", "line": "y"},
            {"speaker": "Third Voice", "line": "z"},
        ]}]
        warnings = cva.check_shot_speaker_complexity(shots)
        self.assertEqual(len(warnings), 1)
        self.assertIn("s1", warnings[0])

    def test_a_shot_with_no_dialogue_is_not_flagged(self):
        shots = [{"shot_id": "s1"}]
        self.assertEqual(cva.check_shot_speaker_complexity(shots), [])


class TestBuildElevenlabsDialogueRequests(unittest.TestCase):
    def test_a_small_single_voice_scene_produces_one_request(self):
        resolved = [
            {"line": "Hello.", "voice_type": "preset", "voice_id": "voice-a-id"},
            {"line": "Still here.", "voice_type": "preset", "voice_id": "voice-a-id"},
        ]
        requests = cva.build_elevenlabs_dialogue_requests(resolved)
        self.assertEqual(len(requests), 1)
        self.assertEqual(requests[0]["model"], "elevenlabs_v4")
        self.assertEqual(len(requests[0]["dialogue"]), 2)
        self.assertEqual(requests[0]["dialogue"][0]["text"], "Hello.")
        self.assertEqual(requests[0]["dialogue"][0]["voice_id"], "voice-a-id")

    def test_exceeding_the_character_cap_splits_into_a_second_request(self):
        resolved = [
            {"line": "a" * 60, "voice_type": "preset", "voice_id": "voice-a-id"},
            {"line": "b" * 60, "voice_type": "preset", "voice_id": "voice-a-id"},
        ]
        requests = cva.build_elevenlabs_dialogue_requests(resolved, max_chars_per_request=100)
        self.assertEqual(len(requests), 2)
        self.assertEqual(len(requests[0]["dialogue"]), 1)
        self.assertEqual(len(requests[1]["dialogue"]), 1)

    def test_exceeding_the_voice_count_cap_splits_into_a_second_request(self):
        resolved = [
            {"line": "a", "voice_type": "preset", "voice_id": "v1"},
            {"line": "b", "voice_type": "preset", "voice_id": "v2"},
            {"line": "c", "voice_type": "preset", "voice_id": "v3"},
        ]
        requests = cva.build_elevenlabs_dialogue_requests(resolved, max_voices_per_request=2)
        self.assertEqual(len(requests), 2)
        self.assertEqual(len(requests[0]["dialogue"]), 2)
        self.assertEqual(len(requests[1]["dialogue"]), 1)

    def test_a_repeated_voice_does_not_count_twice_against_the_voice_cap(self):
        resolved = [
            {"line": "a", "voice_type": "preset", "voice_id": "v1"},
            {"line": "b", "voice_type": "preset", "voice_id": "v1"},
            {"line": "c", "voice_type": "preset", "voice_id": "v1"},
        ]
        requests = cva.build_elevenlabs_dialogue_requests(resolved, max_voices_per_request=1)
        self.assertEqual(len(requests), 1)
        self.assertEqual(len(requests[0]["dialogue"]), 3)


class TestValidateDialogueMode(unittest.TestCase):
    """2026-12-27: Blaz asked for a real, consistent-per-character TTS
    voice path (this module) as an alternative to the existing
    silent_mouth_postdub convention -- a scene needs to say which one
    it's using, validated the same as shot_spec's other scene enums
    (e.g. transition_type). Tested here, not in test_shot_spec.py,
    since that file is already past this project's own 600-line split
    threshold (structural verifier, 2026-12-27)."""

    def test_missing_dialogue_mode_defaults_to_silent_mouth_postdub_and_is_valid(self):
        scene = {"scene_id": "sc01"}
        self.assertEqual(shot_spec.validate_dialogue_mode(scene), [])

    def test_silent_mouth_postdub_and_tts_generated_are_both_valid(self):
        for value in ("silent_mouth_postdub", "tts_generated"):
            scene = {"scene_id": "sc01", "dialogue_mode": value}
            self.assertEqual(shot_spec.validate_dialogue_mode(scene), [])

    def test_an_unknown_dialogue_mode_is_flagged(self):
        scene = {"scene_id": "sc01", "dialogue_mode": "generated_voice"}
        errors = shot_spec.validate_dialogue_mode(scene)
        self.assertEqual(len(errors), 1)
        self.assertIn("sc01", errors[0])
        self.assertIn("generated_voice", errors[0])


class TestValidateSceneTransitionType(unittest.TestCase):
    """transition_type: how a scene cuts INTO the next one -- validated
    the same way as every other scene-level enum field."""

    def test_missing_transition_type_defaults_to_hard_cut_and_is_valid(self):
        scene = {"scene_id": "sc01"}
        self.assertEqual(shot_spec.validate_scene_transition_type(scene), [])

    def test_hard_cut_match_cut_and_fade_to_black_are_all_valid(self):
        for value in ("hard_cut", "match_cut", "fade_to_black"):
            scene = {"scene_id": "sc01", "transition_type": value}
            self.assertEqual(shot_spec.validate_scene_transition_type(scene), [])

    def test_an_unknown_transition_type_is_flagged(self):
        scene = {"scene_id": "sc01", "transition_type": "crossfade"}
        errors = shot_spec.validate_scene_transition_type(scene)
        self.assertEqual(len(errors), 1)
        self.assertIn("sc01", errors[0])
        self.assertIn("crossfade", errors[0])


if __name__ == "__main__":
    unittest.main()
