# audio_score.py -- AUDIO-AGENT-ANALIZA-ZA-CLAUDE-2027-01-02.md: the
# audio_score record each block needs before muxing (prostor, ambience,
# foley sync, voice onset, lip sync, music). Same pattern as
# onkyo_gate.py/pre_generation_gate.py: mechanical checks over declared
# fields, no audio decoding here.
_LIP_SYNC_MAX_OFFSET_MS = 80.0
_FOLEY_SYNC_TOLERANCE_FRAMES = 2


def check_generated_video_audio_discarded(audio_source: str) -> list[str]:
    """Rule 1: the video generator's own audio always carries the
    narrator's echo baked in -- it is never reused, a separate ambience
    track is built instead."""
    if audio_source == "from_video_generation":
        return ["generated video audio is never used directly -- it carries the narrator's echo baked in"]
    return []


def check_lip_sync_offset(offset_ms: float, mouth_state: str) -> list[str]:
    """Rule 5: the lip-sync gate only applies to a line with moving
    lips. KNJIGA-GLASOV.md: adult Axonris's inner monologue keeps the
    mouth still (post-dub) -- an offset is meaningless for it."""
    if mouth_state == "still":
        return []
    if abs(offset_ms) > _LIP_SYNC_MAX_OFFSET_MS:
        return [f"lip sync offset {offset_ms}ms exceeds the {_LIP_SYNC_MAX_OFFSET_MS}ms tolerance"]
    return []


def check_foley_sync_tolerance(cue_time_sec: float, action_time_sec: float, fps: float = 24) -> list[str]:
    """Rule 3: every foley cue is tied to a visible action, tolerance
    2 frames."""
    tolerance_sec = _FOLEY_SYNC_TOLERANCE_FRAMES / fps
    gap = abs(cue_time_sec - action_time_sec)
    if gap > tolerance_sec:
        return [f"foley cue at {cue_time_sec}s is {gap:.3f}s from its action at {action_time_sec}s -- "
                f"tolerance is {_FOLEY_SYNC_TOLERANCE_FRAMES} frames ({tolerance_sec:.3f}s)"]
    return []


def check_ambience_distinct_per_space(blocks: list[dict]) -> list[str]:
    """The exact bug Muse caught in blocks 1-3: office, street and
    kitchen all got the same uniform rain noise. Two DIFFERENT `space`
    values must not share the same ambience `type` -- the same space
    repeating across blocks may reuse its own ambience."""
    seen: dict[str, tuple] = {}
    errors = []
    for b in blocks:
        ambience_type = b.get("ambience", {}).get("type")
        space = b.get("space")
        if ambience_type is None or space is None:
            continue
        if ambience_type in seen and seen[ambience_type] != space:
            errors.append(
                f"space '{space}' (block {b.get('block')}) shares ambience type '{ambience_type}' "
                f"with space '{seen[ambience_type]}' -- each space needs its own acoustic"
            )
        else:
            seen[ambience_type] = space
    return errors


def run_audio_score_review(blocks: list[dict]) -> dict:
    blockers: list[str] = []
    blockers += check_ambience_distinct_per_space(blocks)
    for b in blocks:
        blockers += check_generated_video_audio_discarded(b.get("audio_source"))
        for v in b.get("voice", []):
            blockers += check_lip_sync_offset(v.get("lip_sync_offset_ms", 0.0), v.get("mouth", "still"))
    return {"approved": not blockers, "blockers": blockers}
