# test_production_bible_cli.py -- the --avant-excluded-colors CLI flag wiring.
# 2026-12-26 (G-1257 real repro): scene_pipeline.generate_full_episode() grew an
# avant_excluded_colors parameter to keep a story's reveal-only signature color
# out of pre-reveal shots; this is the CLI's way to supply it without editing
# any .py file. Everything else about main() is covered by hand-verified CLI
# runs (see sample_output/), not unit tests -- this flag is the one new piece
# of parsing logic worth a test.
import os
import tempfile
import unittest
from unittest import mock

import production_bible


class TestAvantExcludedColorsFlag(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.premise_path = os.path.join(self.tmp.name, "premise.txt")
        self.anchor_path = os.path.join(self.tmp.name, "anchor.txt")
        with open(self.premise_path, "w", encoding="utf-8") as f:
            f.write("A story.")
        with open(self.anchor_path, "w", encoding="utf-8") as f:
            f.write("KAI: " + " ".join(["detail"] * 60))
        self.out_path = os.path.join(self.tmp.name, "out.md")

    def _fake_episode(self):
        return {"ready_to_generate": True, "premise": "", "visual_anchor": "", "scenes": [], "shots": [],
                "scene_errors": {}, "preflight": {"ok": True}, "providers_used": []}

    def test_absent_flag_passes_an_empty_exclude_set(self):
        with mock.patch("scene_pipeline.generate_full_episode", return_value=self._fake_episode()) as gen:
            production_bible.main(["--premise", self.premise_path, "--anchor", self.anchor_path,
                                   "--out", self.out_path])
        self.assertEqual(gen.call_args.kwargs.get("avant_excluded_colors"), frozenset())

    def test_flag_is_parsed_into_a_set_of_hex_codes(self):
        with mock.patch("scene_pipeline.generate_full_episode", return_value=self._fake_episode()) as gen:
            production_bible.main(["--premise", self.premise_path, "--anchor", self.anchor_path,
                                   "--out", self.out_path,
                                   "--avant-excluded-colors", "#ff8a3d,#15100c"])
        self.assertEqual(gen.call_args.kwargs.get("avant_excluded_colors"), {"#ff8a3d", "#15100c"})


if __name__ == "__main__":
    unittest.main()


class TestAntiAuraLockFlag(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.premise_path = os.path.join(self.tmp.name, "premise.txt")
        self.anchor_path = os.path.join(self.tmp.name, "anchor.txt")
        with open(self.premise_path, "w", encoding="utf-8") as f:
            f.write("A story.")
        with open(self.anchor_path, "w", encoding="utf-8") as f:
            f.write("KAI: " + " ".join(["detail"] * 60))
        self.out_path = os.path.join(self.tmp.name, "out.md")

    def _fake_episode(self):
        return {"ready_to_generate": True, "premise": "", "visual_anchor": "", "scenes": [], "shots": [],
                "scene_errors": {}, "preflight": {"ok": True}, "providers_used": []}

    def test_absent_flag_defaults_to_off(self):
        with mock.patch("scene_pipeline.generate_full_episode", return_value=self._fake_episode()) as gen:
            production_bible.main(["--premise", self.premise_path, "--anchor", self.anchor_path,
                                   "--out", self.out_path])
        self.assertIs(gen.call_args.kwargs.get("anti_aura_lock"), False)

    def test_flag_turns_it_on(self):
        with mock.patch("scene_pipeline.generate_full_episode", return_value=self._fake_episode()) as gen:
            production_bible.main(["--premise", self.premise_path, "--anchor", self.anchor_path,
                                   "--out", self.out_path, "--anti-aura-lock"])
        self.assertIs(gen.call_args.kwargs.get("anti_aura_lock"), True)
