# test_reference_techniques.py -- TDD for reference_techniques.py, built
# per Muse's reviewed design (G-1260, 2026-12-27): deterministic metrics
# extracted from a real reference transcript (never invented thresholds),
# stored as structured JSONL rules sibling to lessons_learned.jsonl, and
# injected into persona prompts filtered + capped (not prose bloat).
import json
import os
import tempfile
import unittest

import reference_techniques as rt


class TestParseTranscript(unittest.TestCase):
    def test_parses_timestamped_lines(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "t.txt")
            with open(path, "w", encoding="utf-8") as f:
                f.write("[  2.95 ->  76.81] (73.86s) Where's Nysa today?\n")
                f.write("[ 81.36 ->  83.98] (2.62s) My life is pretty normal.\n")
            lines = rt.parse_transcript(path)
        self.assertEqual(len(lines), 2)
        self.assertEqual(lines[0], (2.95, 76.81, "Where's Nysa today?"))
        self.assertEqual(lines[1], (81.36, 83.98, "My life is pretty normal."))

    def test_ignores_blank_or_malformed_lines(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "t.txt")
            with open(path, "w", encoding="utf-8") as f:
                f.write("\n")
                f.write("not a timestamp line at all\n")
                f.write("[  1.00 ->  2.00] (1.00s) Real line.\n")
            lines = rt.parse_transcript(path)
        self.assertEqual(len(lines), 1)


class TestExtractColdopenMetrics(unittest.TestCase):
    def _write(self, d, rows):
        path = os.path.join(d, "t.txt")
        with open(path, "w", encoding="utf-8") as f:
            for start, end, text in rows:
                f.write(f"[{start:7.2f} -> {end:7.2f}] ({end-start:.2f}s) {text}\n")
        return path

    def test_computes_real_metrics_not_invented_ones(self):
        rows = [
            (0.0, 1.0, "Is this it?"),                              # 3 words, protagonist
            (1.0, 2.0, "Request confirmed."),                        # 2 words, system
            (2.0, 3.0, "Acquisition successful."),                   # 2 words, system
            (3.0, 4.0, "There's so much blood. It hurts."),          # 6 words, protagonist
            (4.0, 5.0, "Request confirmed. Acquisition successful."),# 4 words, system
        ]
        with tempfile.TemporaryDirectory() as d:
            path = self._write(d, rows)
            metrics = rt.extract_coldopen_metrics(
                path, window_start_sec=0.0,
                system_voice_pattern=r"request confirmed|acquisition|successful",
            )
        self.assertEqual(metrics["n_lines"], 5)
        self.assertEqual(metrics["median_line_words"], 3)
        self.assertAlmostEqual(metrics["fragment_ratio"], 1.0)  # all lines <= 6 words
        self.assertEqual(metrics["max_consecutive_same_speaker_lines"], 2)  # the two system lines in a row
        self.assertEqual(metrics["first_system_line_within_sec"], 1.0)

    def test_window_start_excludes_earlier_lines(self):
        rows = [
            (0.0, 1.0, "Backstory line one."),
            (1.0, 2.0, "Backstory line two."),
            (10.0, 11.0, "Is this it?"),
        ]
        with tempfile.TemporaryDirectory() as d:
            path = self._write(d, rows)
            metrics = rt.extract_coldopen_metrics(path, window_start_sec=10.0, system_voice_pattern=r"xyz")
        self.assertEqual(metrics["n_lines"], 1)

    def test_no_lines_in_window_is_a_real_error_not_a_silent_zero(self):
        rows = [(0.0, 1.0, "Only an early line.")]
        with tempfile.TemporaryDirectory() as d:
            path = self._write(d, rows)
            with self.assertRaises(ValueError):
                rt.extract_coldopen_metrics(path, window_start_sec=999.0, system_voice_pattern=r"xyz")


class TestSelectRulesForInjection(unittest.TestCase):
    def _rule(self, rule_id, personas=("showrunner",), tags=("cold_open",), confidence="single_reference", status="approved"):
        return {
            "id": rule_id, "personas": list(personas), "status": status, "confidence": confidence,
            "applies_when": {"tags": list(tags)},
            "pattern": "x" * 20, "anti_pattern": "y" * 20,
        }

    def test_matches_persona_and_tag(self):
        rules = [self._rule("A"), self._rule("B", personas=("sakuga",))]
        selected = rt.select_rules_for_injection(rules, persona="showrunner", scene_tags={"cold_open"})
        self.assertEqual([r["id"] for r in selected], ["A"])

    def test_a_rule_not_approved_is_never_injected(self):
        rules = [self._rule("A", status="draft")]
        selected = rt.select_rules_for_injection(rules, persona="showrunner", scene_tags={"cold_open"})
        self.assertEqual(selected, [])

    def test_a_rule_with_no_tag_overlap_is_excluded(self):
        rules = [self._rule("A", tags=("climax",))]
        selected = rt.select_rules_for_injection(rules, persona="showrunner", scene_tags={"cold_open"})
        self.assertEqual(selected, [])

    def test_corroborated_rules_are_preferred_over_single_reference(self):
        rules = [self._rule("A", confidence="single_reference"), self._rule("B", confidence="corroborated")]
        selected = rt.select_rules_for_injection(rules, persona="showrunner", scene_tags={"cold_open"}, max_rules=1)
        self.assertEqual([r["id"] for r in selected], ["B"])

    def test_max_rules_caps_the_count(self):
        rules = [self._rule(str(i)) for i in range(10)]
        selected = rt.select_rules_for_injection(rules, persona="showrunner", scene_tags={"cold_open"}, max_rules=3)
        self.assertEqual(len(selected), 3)

    def test_a_token_budget_too_small_excludes_everything(self):
        rules = [self._rule("A")]
        selected = rt.select_rules_for_injection(rules, persona="showrunner", scene_tags={"cold_open"}, max_tokens=1)
        self.assertEqual(selected, [])


class TestFormatRulesForPrompt(unittest.TestCase):
    def test_empty_list_is_an_empty_string(self):
        self.assertEqual(rt.format_rules_for_prompt([]), "")

    def test_each_rule_cites_its_id(self):
        rules = [{"id": "REF-COLDOPEN-001", "pattern": "short fragments", "anti_pattern": "long composed sentences"}]
        text = rt.format_rules_for_prompt(rules)
        self.assertIn("REF-COLDOPEN-001", text)
        self.assertIn("short fragments", text)
        self.assertIn("long composed sentences", text)


class TestLoadRules(unittest.TestCase):
    def test_loads_one_json_object_per_line(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "rules.jsonl")
            with open(path, "w", encoding="utf-8") as f:
                f.write(json.dumps({"id": "A"}) + "\n")
                f.write(json.dumps({"id": "B"}) + "\n")
            rules = rt.load_rules(path)
        self.assertEqual([r["id"] for r in rules], ["A", "B"])


if __name__ == "__main__":
    unittest.main()
