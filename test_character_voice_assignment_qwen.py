# test_character_voice_assignment_qwen.py -- G-1263.md finding #1 (Gemini,
# verified against the real Higgsfield model schema via models_explore
# before writing any code): elevenlabs_v4's dialogue turns are only
# {text, voice_type, voice_id} -- there is NO per-turn emotion field on
# that model, so "emotion was dropped" is really "elevenlabs_v4 has
# nowhere to put it". qwen_audio_tts (already available through the same
# Higgsfield MCP, no local install/ROCm needed) DOES have a real
# `instruction` field (<=128 chars) plus speech_rate/pitch_rate --
# confirmed live via models_explore(action="get", model_id="qwen_audio_tts").
import unittest

import character_voice_assignment as cva

_LOCKED_ENTRY = {"voice_type": "preset", "voice_id": "chip-voice-id", "pitch_speed_locked": True}
_UNLOCKED_ENTRY = {"voice_type": "preset", "voice_id": "voice-a-id"}


class TestBuildQwenAudioTtsRequests(unittest.TestCase):
    def test_emotion_becomes_the_instruction_field(self):
        resolved = [{**_UNLOCKED_ENTRY, "line": "One more commit.", "emotion": "tired, bitter"}]
        requests = cva.build_qwen_audio_tts_requests(resolved)
        self.assertEqual(len(requests), 1)
        self.assertEqual(requests[0]["model"], "qwen_audio_tts")
        self.assertEqual(requests[0]["prompt"], "One more commit.")
        self.assertEqual(requests[0]["instruction"], "tired, bitter")
        self.assertEqual(requests[0]["voice_type"], "preset")
        self.assertEqual(requests[0]["voice_id"], "voice-a-id")

    def test_one_request_per_line_not_batched(self):
        resolved = [
            {**_UNLOCKED_ENTRY, "line": "a", "emotion": "calm"},
            {**_UNLOCKED_ENTRY, "line": "b", "emotion": "calm"},
        ]
        self.assertEqual(len(cva.build_qwen_audio_tts_requests(resolved)), 2)

    def test_an_instruction_over_128_chars_is_truncated_not_rejected(self):
        long_emotion = "x" * 200
        resolved = [{**_UNLOCKED_ENTRY, "line": "a", "emotion": long_emotion}]
        requests = cva.build_qwen_audio_tts_requests(resolved)
        self.assertEqual(len(requests[0]["instruction"]), 128)

    def test_a_locked_voice_never_gets_a_pitch_rate_or_speech_rate_field(self):
        resolved = [{**_LOCKED_ENTRY, "line": "a", "emotion": "warm, steady"}]
        requests = cva.build_qwen_audio_tts_requests(resolved)
        self.assertNotIn("pitch_rate", requests[0])
        self.assertNotIn("speech_rate", requests[0])

    def test_an_unlocked_voice_may_pass_through_an_explicit_pitch_rate(self):
        resolved = [{**_UNLOCKED_ENTRY, "line": "a", "emotion": "calm", "pitch_rate": 1.1}]
        requests = cva.build_qwen_audio_tts_requests(resolved)
        self.assertEqual(requests[0]["pitch_rate"], 1.1)
