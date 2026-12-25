# test_lessons_learned.py -- TDD for the self-learning librarian (persona 8
# in G-1247): QA rejections get written down so every agent picks them up
# automatically next time, instead of repeating the same mistake.
import json
import os
import tempfile
import unittest

import lessons_learned


class TestAddLesson(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".jsonl", delete=False)
        self.tmp.close()
        self.path = self.tmp.name

    def tearDown(self):
        os.unlink(self.path)

    def test_appends_one_json_line_with_required_fields(self):
        lessons_learned.add_lesson(
            self.path,
            category="sakuga_timing",
            trigger="fast sword swing in a 3s shot crumples the hand",
            rule="split into 2s wind-up + 3s strike instead of one continuous swing",
        )
        with open(self.path, encoding="utf-8") as f:
            lines = f.readlines()
        self.assertEqual(len(lines), 1)
        entry = json.loads(lines[0])
        self.assertEqual(entry["category"], "sakuga_timing")
        self.assertEqual(entry["trigger"], "fast sword swing in a 3s shot crumples the hand")
        self.assertEqual(entry["rule"], "split into 2s wind-up + 3s strike instead of one continuous swing")
        self.assertIn("added_at", entry)

    def test_multiple_calls_append_rather_than_overwrite(self):
        lessons_learned.add_lesson(self.path, category="a", trigger="t1", rule="r1")
        lessons_learned.add_lesson(self.path, category="b", trigger="t2", rule="r2")
        with open(self.path, encoding="utf-8") as f:
            lines = f.readlines()
        self.assertEqual(len(lines), 2)


class TestGetLessons(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".jsonl", delete=False)
        self.tmp.close()
        self.path = self.tmp.name
        lessons_learned.add_lesson(self.path, category="sakuga_timing", trigger="t1", rule="r1")
        lessons_learned.add_lesson(self.path, category="color_continuity", trigger="t2", rule="r2")
        lessons_learned.add_lesson(self.path, category="sakuga_timing", trigger="t3", rule="r3")

    def tearDown(self):
        os.unlink(self.path)

    def test_no_filter_returns_all_lessons(self):
        lessons = lessons_learned.get_lessons(self.path)
        self.assertEqual(len(lessons), 3)

    def test_filter_by_category_returns_only_matching(self):
        lessons = lessons_learned.get_lessons(self.path, category="sakuga_timing")
        self.assertEqual(len(lessons), 2)
        self.assertTrue(all(l["category"] == "sakuga_timing" for l in lessons))

    def test_missing_file_returns_empty_list(self):
        lessons = lessons_learned.get_lessons("does_not_exist.jsonl")
        self.assertEqual(lessons, [])


if __name__ == "__main__":
    unittest.main()
