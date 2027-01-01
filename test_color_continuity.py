# test_color_continuity.py -- GLAS-IN-BARVA-NALOGA-2027-01-01.md: "barva:
# color drift med clipi, frame chaining, LUT/color grade, validator
# barvnega zakona". frame_chain.py already does Type A frame chaining
# (feeding the literal last frame forward); this is the missing
# pixel-level check -- did the rendered clip actually keep the color it
# was seeded with, not just the text-level check_color_law (which only
# looks at prompt text, never rendered pixels). Same mocking convention
# as test_audio_video_mux.py/test_frame_chain.py: subprocess.run is
# mocked, no real ffmpeg process is touched.
import unittest
from unittest.mock import MagicMock, patch

import color_continuity


class TestMeasureFrameColor(unittest.TestCase):
    @patch("color_continuity.subprocess.run")
    def test_parses_yavg_uavg_vavg_from_signalstats_output(self, mock_run):
        mock_run.return_value = MagicMock(
            returncode=0,
            stderr="",
            stdout="frame:0    pts:0      pts_time:0\n"
                   "lavfi.signalstats.YAVG=123.45\n"
                   "lavfi.signalstats.UAVG=130.20\n"
                   "lavfi.signalstats.VAVG=125.60\n",
        )
        color = color_continuity.measure_frame_color("frame.png")
        self.assertAlmostEqual(color["YAVG"], 123.45, places=2)
        self.assertAlmostEqual(color["UAVG"], 130.20, places=2)
        self.assertAlmostEqual(color["VAVG"], 125.60, places=2)
        cmd = mock_run.call_args[0][0]
        self.assertEqual(cmd[0], "ffmpeg")
        self.assertIn("signalstats", " ".join(cmd))

    @patch("color_continuity.subprocess.run")
    def test_raises_a_clear_error_when_signalstats_output_is_missing(self, mock_run):
        mock_run.return_value = MagicMock(returncode=0, stderr="", stdout="no stats here")
        with self.assertRaises(ValueError):
            color_continuity.measure_frame_color("broken.png")


class TestCheckColorDrift(unittest.TestCase):
    def test_small_difference_is_within_tolerance(self):
        prev = {"YAVG": 120.0, "UAVG": 128.0, "VAVG": 128.0}
        nxt = {"YAVG": 122.0, "UAVG": 129.0, "VAVG": 127.0}
        self.assertEqual(color_continuity.check_color_drift(prev, nxt), [])

    def test_a_large_luma_jump_is_flagged(self):
        prev = {"YAVG": 60.0, "UAVG": 128.0, "VAVG": 128.0}
        nxt = {"YAVG": 180.0, "UAVG": 128.0, "VAVG": 128.0}
        errors = color_continuity.check_color_drift(prev, nxt)
        self.assertEqual(len(errors), 1)
        self.assertIn("YAVG", errors[0])

    def test_a_large_chroma_jump_is_flagged(self):
        prev = {"YAVG": 120.0, "UAVG": 100.0, "VAVG": 128.0}
        nxt = {"YAVG": 120.0, "UAVG": 160.0, "VAVG": 128.0}
        errors = color_continuity.check_color_drift(prev, nxt)
        self.assertTrue(any("UAVG" in e for e in errors))


class TestCheckClipChainColorContinuity(unittest.TestCase):
    """The real end-to-end check: last frame of clip N vs first frame of
    clip N+1, for every adjacent pair in a stitched chain."""

    @patch("color_continuity.measure_frame_color")
    def test_two_clips_with_matching_color_pass(self, mock_measure):
        mock_measure.side_effect = [
            {"YAVG": 120.0, "UAVG": 128.0, "VAVG": 128.0},  # sc01 last frame
            {"YAVG": 121.0, "UAVG": 127.0, "VAVG": 129.0},  # sc02 first frame
        ]
        errors = color_continuity.check_clip_chain_color_continuity(["sc01.mp4", "sc02.mp4"])
        self.assertEqual(errors, [])
        self.assertEqual(mock_measure.call_count, 2)

    @patch("color_continuity.measure_frame_color")
    def test_a_drifted_second_clip_is_flagged_by_name(self, mock_measure):
        mock_measure.side_effect = [
            {"YAVG": 60.0, "UAVG": 128.0, "VAVG": 128.0},
            {"YAVG": 200.0, "UAVG": 128.0, "VAVG": 128.0},
        ]
        errors = color_continuity.check_clip_chain_color_continuity(["sc01.mp4", "sc02.mp4"])
        self.assertEqual(len(errors), 1)
        self.assertIn("sc01.mp4", errors[0])
        self.assertIn("sc02.mp4", errors[0])

    def test_a_single_clip_has_nothing_to_compare(self):
        self.assertEqual(color_continuity.check_clip_chain_color_continuity(["sc01.mp4"]), [])
