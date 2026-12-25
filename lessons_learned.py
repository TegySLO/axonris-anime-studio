# lessons_learned.py -- self-learning librarian (persona 8 in G-1247).
# A QA rejection gets written here once; every agent reads it back on
# the next shot so the same mistake (e.g. "fast sword swing crumples the
# hand") doesn't repeat.
import json
import os
from datetime import datetime, timezone


def add_lesson(path: str, category: str, trigger: str, rule: str) -> None:
    entry = {
        "category": category,
        "trigger": trigger,
        "rule": rule,
        "added_at": datetime.now(timezone.utc).isoformat(),
    }
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def get_lessons(path: str, category: str | None = None) -> list[dict]:
    if not os.path.isfile(path):
        return []
    lessons = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            entry = json.loads(line)
            if category is None or entry.get("category") == category:
                lessons.append(entry)
    return lessons
