# persona_prompt.py -- Phase 4 of G-1247: turns the static studio_knowledge/
# *.md docs + lessons_learned.jsonl entries into the real system-prompt text
# an LLM call for one persona would actually use. No LLM/API call here --
# pure, offline composition, so it costs nothing and is safe to run anytime.
import os

import lessons_learned

PERSONA_DOCS = {
    "showrunner": "01_showrunner_dramaturgy.md",
    "settei": "02_settei_character_rules.md",
    "ekonte": "03_ekonte_manga_layout.md",
    "sakuga": "04_sakuga_cinematography.md",
    "video_prompt": "05_video_prompt_7slot_spec.md",
    "seiyuu": "06_seiyuu_foley_audio.md",
}

# 2026-12-26 (Blaz, real repro): a generated environment prompt added floating
# keyboard panels to buildings. It turned out to be grounded in premise.txt's
# own words, but nothing written down would have caught it if it hadn't been --
# every persona needs the world's own limits (food can't be programmed, the
# protagonist has no device, a resident's fix is never durable), not just its
# own craft doc. Optional like lessons_path: a project with no such file yet
# still works, just without this guard.
WORLD_PHYSICS_DOC = "00_world_physics.md"


def build_persona_prompt(persona: str, knowledge_dir: str, lessons_path: str | None = None) -> str:
    if persona not in PERSONA_DOCS:
        raise ValueError(f"unknown persona '{persona}', expected one of {sorted(PERSONA_DOCS)}")

    doc_path = os.path.join(knowledge_dir, PERSONA_DOCS[persona])
    with open(doc_path, encoding="utf-8") as f:
        base = f.read()

    physics_path = os.path.join(knowledge_dir, WORLD_PHYSICS_DOC)
    if os.path.isfile(physics_path):
        with open(physics_path, encoding="utf-8") as f:
            base = f.read() + "\n\n" + base

    if not lessons_path:
        return base

    lessons = lessons_learned.get_lessons(lessons_path, category=persona)
    if not lessons:
        return base

    lesson_lines = "\n".join(f"- {l['rule']} (trigger: {l['trigger']})" for l in lessons)
    return base + "\n\n## Lessons learned from past rejections\n" + lesson_lines
