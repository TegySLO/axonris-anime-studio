# test_vision_qc.py -- TDD for the deterministic post-generation visual QC
# gate (Dōga/Satsuei Kensa, 画面検査): the pipeline validates text BEFORE
# generation but is otherwise blind to the actual pixels -- a pre_reveal
# shot can leak the story's reserved reveal color into the finished frame
# and nothing would notice before expensive 1080p finalisation (Muse's
# P4 finding; independently flagged again by both comparative reviews,
# 2026-12-27, as A2's "vision_qc.py"). build_contact_sheet never touches
# a real ffmpeg process (subprocess.run mocked); check_for_excluded_colors
# never touches a real file (cv2.imread mocked with a synthetic frame).
import unittest
from unittest.mock import patch, MagicMock

import numpy as np

import vision_qc


class TestBuildContactSheet(unittest.TestCase):
    @patch("vision_qc.subprocess.run")
    def test_builds_a_3x3_tile_filter_from_one_frame_per_cell(self, mock_run):
        mock_run.return_value = MagicMock(returncode=0, stderr="")
        vision_qc.build_contact_sheet("draft.mp4", "contact_sheet.png")
        cmd = mock_run.call_args[0][0]
        vf = cmd[cmd.index("-vf") + 1]
        self.assertIn("tile=3x3", vf)
        self.assertIn("-i", cmd)
        self.assertIn("draft.mp4", cmd)
        self.assertIn("contact_sheet.png", cmd)

    @patch("vision_qc.subprocess.run")
    def test_nonzero_returncode_is_reported_as_not_ok(self, mock_run):
        mock_run.return_value = MagicMock(returncode=1, stderr="no such file")
        result = vision_qc.build_contact_sheet("missing.mp4", "out.png")
        self.assertFalse(result["ok"])
        self.assertIn("no such file", result["message"])

    @patch("vision_qc.subprocess.run")
    def test_uses_create_no_window_on_the_subprocess_call(self, mock_run):
        mock_run.return_value = MagicMock(returncode=0, stderr="")
        vision_qc.build_contact_sheet("draft.mp4", "contact_sheet.png")
        self.assertEqual(mock_run.call_args[1].get("creationflags"), vision_qc._NO_WINDOW)


class TestCheckForExcludedColors(unittest.TestCase):
    def _bgr_frame(self, hex_color, size=10):
        # cv2 loads images as BGR, not RGB -- the synthetic fixture must
        # match that order or the test would pass for the wrong reason.
        h = hex_color.lstrip("#")
        r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
        frame = np.zeros((size, size, 3), dtype=np.uint8)
        frame[:, :] = (b, g, r)
        return frame

    @patch("vision_qc.cv2.imread")
    def test_a_frame_entirely_in_the_excluded_color_is_flagged(self, mock_imread):
        mock_imread.return_value = self._bgr_frame("#ff8a3d")
        result = vision_qc.check_for_excluded_colors("frame.png", {"#ff8a3d"})
        self.assertFalse(result["ok"])
        self.assertIn("#ff8a3d", result["leaked_colors"])

    @patch("vision_qc.cv2.imread")
    def test_a_frame_with_none_of_the_excluded_colors_passes(self, mock_imread):
        mock_imread.return_value = self._bgr_frame("#334455")
        result = vision_qc.check_for_excluded_colors("frame.png", {"#ff8a3d"})
        self.assertTrue(result["ok"])
        self.assertEqual(result["leaked_colors"], [])

    @patch("vision_qc.cv2.imread")
    def test_a_handful_of_stray_pixels_under_the_threshold_does_not_flag(self, mock_imread):
        frame = self._bgr_frame("#334455", size=100)
        frame[0, 0] = (0x3d, 0x8a, 0xff)  # one stray BGR pixel matching #ff8a3d
        mock_imread.return_value = frame
        result = vision_qc.check_for_excluded_colors("frame.png", {"#ff8a3d"})
        self.assertTrue(result["ok"])

    def test_an_unreadable_image_is_reported_as_not_ok(self):
        with patch("vision_qc.cv2.imread", return_value=None):
            result = vision_qc.check_for_excluded_colors("missing.png", {"#ff8a3d"})
        self.assertFalse(result["ok"])
        self.assertIn("could not be read", result["message"])
