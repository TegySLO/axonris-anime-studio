# test_frame_chain.py -- TDD for the FFmpeg frame-chaining helpers
# (Phase 2 of G-1247 / studio_knowledge/05_video_prompt_7slot_spec.md).
# These never touch a real ffmpeg process: subprocess.run is mocked so the
# tests check the exact command built, not video output.
import subprocess
import unittest
from unittest.mock import patch, MagicMock

import frame_chain


class TestExtractLastFrame(unittest.TestCase):
    @patch("frame_chain.subprocess.run")
    def test_builds_the_sseof_last_frame_command(self, mock_run):
        mock_run.return_value = MagicMock(returncode=0, stderr="")
        result = frame_chain.extract_last_frame("shot_01.mp4", "shot_01_last_frame.png")
        cmd = mock_run.call_args[0][0]
        self.assertIn("-sseof", cmd)
        self.assertIn("-0.04", cmd)
        self.assertIn("-i", cmd)
        self.assertIn("shot_01.mp4", cmd)
        self.assertIn("-frames:v", cmd)
        self.assertIn("1", cmd)
        self.assertIn("shot_01_last_frame.png", cmd)
        self.assertTrue(result["ok"])

    @patch("frame_chain.subprocess.run")
    def test_uses_create_no_window_on_the_subprocess_call(self, mock_run):
        mock_run.return_value = MagicMock(returncode=0, stderr="")
        frame_chain.extract_last_frame("shot_01.mp4", "shot_01_last_frame.png")
        self.assertEqual(mock_run.call_args[1].get("creationflags"), frame_chain._NO_WINDOW)

    @patch("frame_chain.subprocess.run")
    def test_nonzero_returncode_is_reported_as_not_ok(self, mock_run):
        mock_run.return_value = MagicMock(returncode=1, stderr="no such file")
        result = frame_chain.extract_last_frame("missing.mp4", "out.png")
        self.assertFalse(result["ok"])
        self.assertIn("no such file", result["message"])

    @patch("frame_chain.subprocess.run")
    def test_trim_out_sec_seeks_from_the_start_instead_of_the_raw_end(self, mock_run):
        # G-1248: a shot editorially trimmed to its strongest 1.2s out of a
        # raw 3.0s generation must hand back the frame at that trim point,
        # not the end of the untrimmed clip -- otherwise the next
        # frame-chained shot jumps 1.8s into the future.
        mock_run.return_value = MagicMock(returncode=0, stderr="")
        frame_chain.extract_last_frame("shot_01.mp4", "shot_01_last_frame.png", trim_out_sec=1.5)
        cmd = mock_run.call_args[0][0]
        self.assertNotIn("-sseof", cmd)
        self.assertIn("-ss", cmd)
        idx = cmd.index("-ss")
        self.assertEqual(cmd[idx + 1], "1.5")


class TestStitchShotsCpuX264(unittest.TestCase):
    @patch("frame_chain.subprocess.run")
    @patch("frame_chain.tempfile.NamedTemporaryFile")
    def test_uses_libx264_never_amd_gpu_encoder(self, mock_tmp, mock_run):
        mock_tmp.return_value.__enter__.return_value.name = "concat_list.txt"
        mock_run.return_value = MagicMock(returncode=0, stderr="")
        frame_chain.stitch_shots_cpu_x264(["shot_01.mp4", "shot_02.mp4"], "final.mp4")
        cmd = mock_run.call_args[0][0]
        self.assertIn("-c:v", cmd)
        idx = cmd.index("-c:v")
        self.assertEqual(cmd[idx + 1], "libx264")
        self.assertNotIn("h264_amf", cmd)
        self.assertNotIn("hevc_amf", cmd)

    @patch("frame_chain.subprocess.run")
    @patch("frame_chain.tempfile.NamedTemporaryFile")
    def test_uses_concat_demuxer_with_all_shot_paths(self, mock_tmp, mock_run):
        written = []
        fake_file = MagicMock()
        fake_file.name = "concat_list.txt"
        fake_file.write.side_effect = lambda s: written.append(s)
        mock_tmp.return_value.__enter__.return_value = fake_file
        mock_run.return_value = MagicMock(returncode=0, stderr="")
        frame_chain.stitch_shots_cpu_x264(["shot_01.mp4", "shot_02.mp4", "shot_03.mp4"], "final.mp4")
        concat_contents = "".join(written)
        for shot in ("shot_01.mp4", "shot_02.mp4", "shot_03.mp4"):
            self.assertIn(shot, concat_contents)

    @patch("frame_chain.subprocess.run")
    @patch("frame_chain.tempfile.NamedTemporaryFile")
    def test_nonzero_returncode_is_reported_as_not_ok(self, mock_tmp, mock_run):
        mock_tmp.return_value.__enter__.return_value.name = "concat_list.txt"
        mock_run.return_value = MagicMock(returncode=1, stderr="codec error")
        result = frame_chain.stitch_shots_cpu_x264(["shot_01.mp4"], "final.mp4")
        self.assertFalse(result["ok"])
        self.assertIn("codec error", result["message"])

    @patch("frame_chain.subprocess.run")
    @patch("frame_chain.tempfile.NamedTemporaryFile")
    def test_a_shot_dict_with_editorial_trim_writes_inpoint_and_outpoint(self, mock_tmp, mock_run):
        # G-1248: editorial_trim means the concat demuxer must only play
        # the trimmed window of a raw generation, via its own
        # inpoint/outpoint directives -- not the whole raw clip.
        written = []
        fake_file = MagicMock()
        fake_file.name = "concat_list.txt"
        fake_file.write.side_effect = lambda s: written.append(s)
        mock_tmp.return_value.__enter__.return_value = fake_file
        mock_run.return_value = MagicMock(returncode=0, stderr="")
        trimmed_shot = {"path": "shot_01.mp4", "inpoint": 0.3, "outpoint": 1.5}
        frame_chain.stitch_shots_cpu_x264([trimmed_shot, "shot_02.mp4"], "final.mp4")
        concat_contents = "".join(written)
        self.assertIn("shot_01.mp4", concat_contents)
        self.assertIn("inpoint 0.3", concat_contents)
        self.assertIn("outpoint 1.5", concat_contents)
        self.assertIn("shot_02.mp4", concat_contents)
        self.assertNotIn("inpoint", concat_contents.split("shot_02.mp4")[1])


if __name__ == "__main__":
    unittest.main()
