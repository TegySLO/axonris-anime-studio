# test_persona_prompt.py -- TDD for Phase 4 of G-1247: turning the static
# studio_knowledge/*.md docs + lessons_learned.jsonl entries into the real
# system-prompt text an LLM call for one persona would actually use. No
# LLM/API calls here -- this is pure, offline composition.
import os
import tempfile
import unittest

import persona_prompt


class TestBuildPersonaPrompt(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        with open(os.path.join(self.tmp, "01_showrunner_dramaturgy.md"), "w", encoding="utf-8") as f:
            f.write("# Showrunner\n\nKishouketsu structure rules.\n")

    def test_unknown_persona_raises(self):
        with self.assertRaises(ValueError):
            persona_prompt.build_persona_prompt("not_a_real_persona", self.tmp)

    def test_builds_prompt_from_the_real_doc_file(self):
        result = persona_prompt.build_persona_prompt("showrunner", self.tmp)
        self.assertIn("Kishouketsu structure rules.", result)

    def test_no_lessons_path_returns_base_doc_unchanged_when_no_world_physics_doc(self):
        result = persona_prompt.build_persona_prompt("showrunner", self.tmp)
        self.assertEqual(result, "# Showrunner\n\nKishouketsu structure rules.\n")

    def test_world_physics_doc_is_prepended_for_every_persona(self):
        # 2026-12-26 (Blaz, real repro): a generated environment prompt added
        # floating keyboard panels to buildings -- actually grounded in the
        # premise, but with no written rule, nothing would have caught it if
        # it hadn't been. Every persona must see the world's own limits, not
        # just its own craft doc.
        with open(os.path.join(self.tmp, "00_world_physics.md"), "w", encoding="utf-8") as f:
            f.write("# World physics\n\nFood can never be programmed.\n")
        result = persona_prompt.build_persona_prompt("showrunner", self.tmp)
        self.assertIn("Food can never be programmed.", result)
        self.assertIn("Kishouketsu structure rules.", result)

    def test_missing_world_physics_doc_does_not_crash(self):
        result = persona_prompt.build_persona_prompt("showrunner", self.tmp)
        self.assertIn("Kishouketsu structure rules.", result)

    def test_appends_lessons_for_matching_category(self):
        lessons_path = os.path.join(self.tmp, "lessons_learned.jsonl")
        persona_prompt.lessons_learned.add_lesson(
            lessons_path, "showrunner", "subplot dropped mid-story", "every subplot opened in Ki must close by Ketsu"
        )
        result = persona_prompt.build_persona_prompt("showrunner", self.tmp, lessons_path=lessons_path)
        self.assertIn("every subplot opened in Ki must close by Ketsu", result)
        self.assertIn("subplot dropped mid-story", result)

    def test_lessons_for_a_different_category_are_not_included(self):
        lessons_path = os.path.join(self.tmp, "lessons_learned.jsonl")
        persona_prompt.lessons_learned.add_lesson(
            lessons_path, "sakuga", "fast sword swing crumples the hand", "slow the swing or split into 2 shots"
        )
        result = persona_prompt.build_persona_prompt("showrunner", self.tmp, lessons_path=lessons_path)
        self.assertNotIn("crumples the hand", result)

    def test_missing_lessons_file_does_not_crash(self):
        result = persona_prompt.build_persona_prompt(
            "showrunner", self.tmp, lessons_path=os.path.join(self.tmp, "does_not_exist.jsonl")
        )
        self.assertEqual(result, "# Showrunner\n\nKishouketsu structure rules.\n")


if __name__ == "__main__":
    unittest.main()
