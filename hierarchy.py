# hierarchy.py -- GLOBOKA-ANALIZA-MANGA-MONOLOG-TEMPO-2027-01-01.md, section 1+4.
#
# epizoda -> sekvenca -> scena -> beat -> kader -> generacijski blok.
# Every persona must know its own position card (where it is in this
# chain) -- a writer without position writes too fast (evidence: manga v1,
# death+reincarnation+world in 32 s because nothing told it otherwise).
from __future__ import annotations

_LEVELS = ("episode_id", "sequence_id", "scene_id", "beat_id", "shot_id", "block_id")


def build_position_card(
    *, episode_id: str, sequence_id: str | None = None, scene_id: str | None = None,
    beat_id: str | None = None, shot_id: str | None = None, block_id: str | None = None,
    function: str = "", prev_scene_id: str | None = None, next_scene_id: str | None = None,
) -> dict:
    return {
        "episode_id": episode_id,
        "sequence_id": sequence_id,
        "scene_id": scene_id,
        "beat_id": beat_id,
        "shot_id": shot_id,
        "block_id": block_id,
        "function": function,
        "prev_scene_id": prev_scene_id,
        "next_scene_id": next_scene_id,
    }


def validate_shot_has_position(shot: dict) -> list[str]:
    """A shot with no hierarchy ids has no reaction check, no ledger update, no
    state context -- exactly the gap ANALIZA-REFERENCE-IN-PISATELJ names as
    the main cause of the metronome/fire-before-ignition bugs."""
    errors = []
    for level in ("episode_id", "sequence_id", "scene_id", "beat_id"):
        if not shot.get(level):
            errors.append(f"shot {shot.get('shot_id', '<missing shot_id>')} has no {level} -- missing position card")
    return errors
