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


class TestMuxAppliesLoudnormAndDurationCheck(unittest.TestCase):
    """2026-12-27 (Muse pixel review of sc00_FINAL.mp4, real ffprobe measurement):
    the shipped mux was -17.4 LUFS integrated against doc 06's own -14 LUFS target,
    and the audio track (14.5s) ended 1.69s before the video (16.17s) with no check
    catching it -- "silence for the last ~2s" was invisible until someone measured
    the real file. Both are real, cheap, deterministic things this module can catch
    itself instead of relying on a human noticing after the fact."""

    @patch("audio_video_mux.subprocess.run")
    def test_loudnorm_is_applied_to_the_mixed_audio_at_the_doc_06_target(self, mock_run):
        mock_run.return_value = MagicMock(returncode=0, stderr="")
        audio_video_mux.mux_dialogue_audio(
            "s.mp4", [{"path": "a.wav", "onset_sec": 0.0}], "out.mp4"
        )
        cmd = mock_run.call_args[0][0]
        filter_complex = cmd[cmd.index("-filter_complex") + 1]
        self.assertIn("loudnorm=I=-14", filter_complex)

    @patch("audio_video_mux.subprocess.run")
    def test_no_dialogue_clips_still_succeeds_without_a_duration_warning(self, mock_run):
        mock_run.return_value = MagicMock(returncode=0, stderr="")
        result = audio_video_mux.mux_dialogue_audio("s.mp4", [], "out.mp4")
        self.assertTrue(result["ok"])
        self.assertNotIn("duration_mismatch_sec", result)

    @patch("audio_video_mux.subprocess.run")
    def test_audio_shorter_than_video_by_more_than_the_tolerance_is_a_reported_warning(self, mock_run):
        mock_run.return_value = MagicMock(returncode=0, stderr="")
        result = audio_video_mux.mux_dialogue_audio(
            "s.mp4", [{"path": "a.wav", "onset_sec": 0.0}], "out.mp4",
            video_duration_sec=16.17, audio_duration_sec=14.5,
        )
        self.assertTrue(result["ok"])
        self.assertAlmostEqual(result["duration_mismatch_sec"], 1.67, places=1)

    @patch("audio_video_mux.subprocess.run")
    def test_video_duration_given_pads_the_audio_so_it_never_ships_short(self, mock_run):
        # Muse 'zadnji krog' review P0-2: reporting duration_mismatch_sec was
        # not enough -- "nothing blocks, trims, pads, or fails" -- the sc00
        # defect (audio ends 1.69s early) would still ship. apad pads the
        # mixed track with silence up to the real video length, which is the
        # one of {fail-closed, auto-pad} that still produces a usable file.
        mock_run.return_value = MagicMock(returncode=0, stderr="")
        audio_video_mux.mux_dialogue_audio(
            "s.mp4", [{"path": "a.wav", "onset_sec": 0.0}], "out.mp4",
            video_duration_sec=16.17, audio_duration_sec=14.5,
        )
        cmd = mock_run.call_args[0][0]
        filter_complex = cmd[cmd.index("-filter_complex") + 1]
        self.assertIn("apad=whole_dur=16.17", filter_complex)

    @patch("audio_video_mux.subprocess.run")
    def test_no_video_duration_given_does_not_pad(self, mock_run):
        mock_run.return_value = MagicMock(returncode=0, stderr="")
        audio_video_mux.mux_dialogue_audio(
            "s.mp4", [{"path": "a.wav", "onset_sec": 0.0}], "out.mp4"
        )
        cmd = mock_run.call_args[0][0]
        filter_complex = cmd[cmd.index("-filter_complex") + 1]
        self.assertNotIn("apad", filter_complex)

    @patch("audio_video_mux.subprocess.run")
    def test_durations_within_tolerance_report_no_mismatch(self, mock_run):
        mock_run.return_value = MagicMock(returncode=0, stderr="")
        result = audio_video_mux.mux_dialogue_audio(
            "s.mp4", [{"path": "a.wav", "onset_sec": 0.0}], "out.mp4",
            video_duration_sec=16.0, audio_duration_sec=15.8,
        )
        self.assertNotIn("duration_mismatch_sec", result)


class TestAssembleScene(unittest.TestCase):
    """2026-12-27 (Muse 'zadnji krog' review, P0-2: 'mux_dialogue_audio
    still has no caller anywhere in the repo ... the island pattern
    persists'). assemble_scene is that caller: it measures both real
    durations via ffprobe itself, so a real assembly script has one
    function to call instead of a manual ffprobe step nobody wrote."""

    @patch("audio_video_mux.subprocess.run")
    def test_ffprobes_video_and_audio_then_muxes_with_both_durations(self, mock_run):
        def fake_run(cmd, **kwargs):
            if cmd[0] == "ffprobe" and "s.mp4" in cmd:
                return MagicMock(returncode=0, stderr="", stdout="16.17\n")
            if cmd[0] == "ffprobe" and "a.wav" in cmd:
                return MagicMock(returncode=0, stderr="", stdout="14.5\n")
            return MagicMock(returncode=0, stderr="")  # the ffmpeg mux call itself

        mock_run.side_effect = fake_run

        result = audio_video_mux.assemble_scene(
            "s.mp4", [{"path": "a.wav", "onset_sec": 0.0}], "out.mp4"
        )

        self.assertTrue(result["ok"])
        self.assertAlmostEqual(result["duration_mismatch_sec"], 1.67, places=1)
        mux_call = next(c for c in mock_run.call_args_list if c.args[0][0] == "ffmpeg")
        filter_complex = mux_call.args[0][mux_call.args[0].index("-filter_complex") + 1]
        self.assertIn("apad=whole_dur=16.17", filter_complex)

    @patch("audio_video_mux.subprocess.run")
    def test_no_audio_clips_only_ffprobes_the_video(self, mock_run):
        def fake_run(cmd, **kwargs):
            if cmd[0] == "ffprobe":
                return MagicMock(returncode=0, stderr="", stdout="10.0\n")
            return MagicMock(returncode=0, stderr="")

        mock_run.side_effect = fake_run

        result = audio_video_mux.assemble_scene("s.mp4", [], "out.mp4")

        self.assertTrue(result["ok"])
        self.assertNotIn("duration_mismatch_sec", result)


class TestMeasureLufs(unittest.TestCase):
    """AUDIO-ODDELEK-SPEC-2027-01-01.md: 'analiziraj clip, izmeri LUFS' --
    a clip-analysis step a reviewer/Onkyo gate can run on an already-
    rendered file, using the same loudnorm filter as the final mix
    target (_LOUDNORM), in analysis-only mode (print_format=json,
    no second pass/output file)."""

    @patch("audio_video_mux.subprocess.run")
    def test_parses_integrated_lufs_from_ffmpeg_loudnorm_json_report(self, mock_run):
        mock_run.return_value = MagicMock(
            returncode=0,
            stderr='[Parsed_loudnorm_0 @ 0x0] \n{\n\t"input_i" : "-17.40",\n\t"input_tp" : "-3.10"\n}\n',
        )
        lufs = audio_video_mux.measure_lufs("sc00_FINAL.mp4")
        self.assertAlmostEqual(lufs, -17.40, places=2)
        cmd = mock_run.call_args[0][0]
        self.assertEqual(cmd[0], "ffmpeg")
        self.assertIn("sc00_FINAL.mp4", cmd)
        self.assertIn("loudnorm=print_format=json", " ".join(cmd))

    @patch("audio_video_mux.subprocess.run")
    def test_raises_a_clear_error_when_ffmpeg_output_has_no_json_report(self, mock_run):
        mock_run.return_value = MagicMock(returncode=0, stderr="no loudnorm output here")
        with self.assertRaises(ValueError):
            audio_video_mux.measure_lufs("broken.mp4")


class TestDetectOnsetsSec(unittest.TestCase):
    """'izmeri ... onsete' -- where real sound activity starts in an
    existing clip (ffmpeg silencedetect's silence_end timestamps), used
    to check a dialogue/SFX cue's claimed onset_sec against what the
    rendered clip actually contains."""

    @patch("audio_video_mux.subprocess.run")
    def test_parses_silence_end_timestamps_as_onsets(self, mock_run):
        mock_run.return_value = MagicMock(
            returncode=0,
            stderr=(
                "[silencedetect @ 0x0] silence_start: 0\n"
                "[silencedetect @ 0x0] silence_end: 1.234 | silence_duration: 1.234\n"
                "[silencedetect @ 0x0] silence_start: 3.0\n"
                "[silencedetect @ 0x0] silence_end: 5.678 | silence_duration: 2.678\n"
            ),
        )
        onsets = audio_video_mux.detect_onsets_sec("line1.wav")
        self.assertEqual(onsets, [1.234, 5.678])

    @patch("audio_video_mux.subprocess.run")
    def test_no_silence_detected_means_no_onsets(self, mock_run):
        mock_run.return_value = MagicMock(returncode=0, stderr="")
        self.assertEqual(audio_video_mux.detect_onsets_sec("line1.wav"), [])
