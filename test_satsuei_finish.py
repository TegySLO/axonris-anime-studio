# test_satsuei_finish.py -- TDD for the deterministic Satsuei (撮影, digital
# photography/compositing) finishing pass. Real studios run a compositing
# department between raw generated/drawn cuts and the edit -- level the
# black point to the story's own reserved shadow color, add a soft bloom
# on the story's own reserved glow color, and lay a subtle film grain so
# raw AI clips read as one finished film instead of separate flat renders
# (Muse + Gemini comparative reviews, both independently, 2026-12-27).
# Never touches a real ffmpeg process: subprocess.run is mocked so the
# tests check the exact command built, not video output.
import unittest
from unittest.mock import patch, MagicMock

import satsuei_finish


class TestFinishShot(unittest.TestCase):
    @patch("satsuei_finish.subprocess.run")
    def test_uses_libx264_never_amd_gpu_encoder(self, mock_run):
        mock_run.return_value = MagicMock(returncode=0, stderr="")
        satsuei_finish.finish_shot("raw.mp4", "finished.mp4")
        cmd = mock_run.call_args[0][0]
        self.assertIn("-c:v", cmd)
        idx = cmd.index("-c:v")
        self.assertEqual(cmd[idx + 1], "libx264")
        self.assertNotIn("h264_amf", cmd)
        self.assertNotIn("hevc_amf", cmd)

    @patch("satsuei_finish.subprocess.run")
    def test_locks_output_to_24fps_anime_cadence(self, mock_run):
        # Muse/Gemini: 60fps interpolation (RIFE/Flowframes) destroys
        # anime's on-twos/threes cadence -- the finishing pass must never
        # raise the frame rate, only grade/composite it.
        mock_run.return_value = MagicMock(returncode=0, stderr="")
        satsuei_finish.finish_shot("raw.mp4", "finished.mp4")
        cmd = mock_run.call_args[0][0]
        self.assertIn("-r", cmd)
        idx = cmd.index("-r")
        self.assertEqual(cmd[idx + 1], "24")

    @patch("satsuei_finish.subprocess.run")
    def test_filtergraph_lifts_black_point_to_the_story_shadow_color(self, mock_run):
        mock_run.return_value = MagicMock(returncode=0, stderr="")
        satsuei_finish.finish_shot("raw.mp4", "finished.mp4", black_level_hex="#15100c")
        cmd = mock_run.call_args[0][0]
        vf = cmd[cmd.index("-vf") + 1]
        self.assertIn("colorlevels", vf)
        # #15100c -> r=0x15/255, g=0x10/255, b=0x0c/255
        self.assertIn(f"rimin={0x15 / 255:.4f}", vf)
        self.assertIn(f"gimin={0x10 / 255:.4f}", vf)
        self.assertIn(f"bimin={0x0c / 255:.4f}", vf)

    @patch("satsuei_finish.subprocess.run")
    def test_filtergraph_adds_bloom_keyed_on_the_story_glow_color(self, mock_run):
        mock_run.return_value = MagicMock(returncode=0, stderr="")
        satsuei_finish.finish_shot("raw.mp4", "finished.mp4", bloom_hex="#ff8a3d")
        cmd = mock_run.call_args[0][0]
        vf = cmd[cmd.index("-vf") + 1]
        self.assertIn("colorkey=0xff8a3d", vf)
        self.assertIn("gblur", vf)

    @patch("satsuei_finish.subprocess.run")
    def test_filtergraph_adds_subtle_grain(self, mock_run):
        mock_run.return_value = MagicMock(returncode=0, stderr="")
        satsuei_finish.finish_shot("raw.mp4", "finished.mp4")
        cmd = mock_run.call_args[0][0]
        vf = cmd[cmd.index("-vf") + 1]
        self.assertIn("noise=alls=4:allf=t", vf)

    @patch("satsuei_finish.subprocess.run")
    def test_uses_create_no_window_on_the_subprocess_call(self, mock_run):
        mock_run.return_value = MagicMock(returncode=0, stderr="")
        satsuei_finish.finish_shot("raw.mp4", "finished.mp4")
        self.assertEqual(mock_run.call_args[1].get("creationflags"), satsuei_finish._NO_WINDOW)

    @patch("satsuei_finish.subprocess.run")
    def test_nonzero_returncode_is_reported_as_not_ok(self, mock_run):
        mock_run.return_value = MagicMock(returncode=1, stderr="no such filter")
        result = satsuei_finish.finish_shot("raw.mp4", "finished.mp4")
        self.assertFalse(result["ok"])
        self.assertIn("no such filter", result["message"])

    @patch("satsuei_finish.subprocess.run")
    def test_ok_result_reports_the_output_path(self, mock_run):
        mock_run.return_value = MagicMock(returncode=0, stderr="")
        result = satsuei_finish.finish_shot("raw.mp4", "finished.mp4")
        self.assertTrue(result["ok"])
        self.assertEqual(result["output_path"], "finished.mp4")

    def test_an_invalid_hex_color_is_rejected_before_any_subprocess_call(self):
        with self.assertRaises(ValueError):
            satsuei_finish.finish_shot("raw.mp4", "finished.mp4", black_level_hex="not-a-color")
