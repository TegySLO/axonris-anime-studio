# character_depth.py -- VODENJE-UPORABNIKA-VRATA-PREGLEDA-2027-01-01.md gate 2
# + ODGOVOR-MUSE-NA-CLAUDE's golden example 2: a character needs a concrete
# job/habit, a concrete bond or loss, and a concrete reason for their goal,
# or the writer's own review must fail them before the user ever sees it.
from __future__ import annotations

_REQUIRED_FIELDS = ("concrete_job", "concrete_bond", "concrete_goal_reason")


def check_character_depth(character: dict) -> list[str]:
    name = character.get("name", "<unnamed character>")
    return [
        f"{name} is missing '{field}' -- generic character, fails the writer's own review gate"
        for field in _REQUIRED_FIELDS
        if not character.get(field)
    ]
