# test_audio_video_mux.py -- TDD for the real missing step Blaz asked
# about (2026-12-27): video comes back from Higgsfield with lips moving
# but NO audio (silent_mouth_postdub convention -- see
# character_voice_assignment.py/shot_spec.validate_dialogue_mode), TTS
# speech is generated separately per line (generate_audio), and this
# module is what actually combines them into one finished clip.
# Like frame_chain.py, this never touches a real ffmpeg process:
# subprocess.run is mocked so tests check the exact command built.
import subprocess
import unittest
from unittest.mock import MagicMock, patch

import audio_video_mux


class TestMuxDialogueAudio(unittest.TestCase):
    @patch("audio_video_mux.subprocess.run")
    def test_a_single_clip_at_onset_zero_builds_the_expected_command(self, mock_run):
        mock_run.return_value = MagicMock(returncode=0, stderr="")
        result = audio_video_mux.mux_dialogue_audio(
            "sc00_sh01.mp4", [{"path": "line1.wav", "onset_sec": 0.0}], "sc00_sh01_dubbed.mp4"
        )
        cmd = mock_run.call_args[0][0]
        self.assertEqual(cmd[0], "ffmpeg")
        self.assertIn("-i", cmd)
        self.assertIn("sc00_sh01.mp4", cmd)
        self.assertIn("line1.wav", cmd)
        # video is never re-encoded -- no GPU risk, and it's the fast path
        self.assertIn("-c:v", cmd)
        self.assertIn("copy", cmd)
        self.assertIn("sc00_sh01_dubbed.mp4", cmd)
        self.assertTrue(result["ok"])

    @patch("audio_video_mux.subprocess.run")
    def test_a_nonzero_onset_adds_an_adelay_filter_in_milliseconds(self, mock_run):
        mock_run.return_value = MagicMock(returncode=0, stderr="")
        audio_video_mux.mux_dialogue_audio(
            "s.mp4", [{"path": "line1.wav", "onset_sec": 1.5}], "out.mp4"
        )
        cmd = mock_run.call_args[0][0]
        filter_complex = cmd[cmd.index("-filter_complex") + 1]
        self.assertIn("adelay=1500", filter_complex)

    @patch("audio_video_mux.subprocess.run")
    def test_two_clips_are_mixed_together_not_just_the_first_one_kept(self, mock_run):
        mock_run.return_value = MagicMock(returncode=0, stderr="")
        audio_video_mux.mux_dialogue_audio(
            "s.mp4",
            [{"path": "a.wav", "onset_sec": 0.0}, {"path": "b.wav", "onset_sec": 2.0}],
            "out.mp4",
        )
        cmd = mock_run.call_args[0][0]
        self.assertEqual(cmd.count("a.wav"), 1)
        self.assertEqual(cmd.count("b.wav"), 1)
        filter_complex = cmd[cmd.index("-filter_complex") + 1]
        self.assertIn("amix=inputs=2", filter_complex)

    @patch("audio_video_mux.subprocess.run")
    def test_no_dialogue_clips_just_copies_the_silent_video_through(self, mock_run):
        mock_run.return_value = MagicMock(returncode=0, stderr="")
        result = audio_video_mux.mux_dialogue_audio("s.mp4", [], "out.mp4")
        cmd = mock_run.call_args[0][0]
        self.assertNotIn("-filter_complex", cmd)
        self.assertTrue(result["ok"])

    @patch("audio_video_mux.subprocess.run")
    def test_uses_create_no_window_on_the_subprocess_call(self, mock_run):
        mock_run.return_value = MagicMock(returncode=0, stderr="")
        audio_video_mux.mux_dialogue_audio("s.mp4", [{"path": "a.wav", "onset_sec": 0.0}], "out.mp4")
        self.assertEqual(mock_run.call_args[1].get("creationflags"), audio_video_mux._NO_WINDOW)

    @patch("audio_video_mux.subprocess.run")
    def test_nonzero_returncode_is_reported_as_not_ok(self, mock_run):
        mock_run.return_value = MagicMock(returncode=1, stderr="no such file")
        result = audio_video_mux.mux_dialogue_audio("missing.mp4", [], "out.mp4")
        self.assertFalse(result["ok"])
        self.assertIn("no such file", result["message"])


if __name__ == "__main__":
    unittest.main()
