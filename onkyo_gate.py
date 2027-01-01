# onkyo_gate.py -- deterministic Onkyo (sound director) veto gate.
# AUDIO-ODDELEK-SPEC-2027-01-01.md: music ducking, audio reaching the
# last frame, voices not overlapping a shot -- same pattern as
# production_gates.py's Sakkan/Enshutsu gates: mechanical checks over
# data the pipeline already produces (measured LUFS, durations,
# dialogue speaker lists), no LLM call needed for a go/no-go veto.
import character_voice_assignment as cva

_DUCKING_MIN_HEADROOM_DB = 6.0
_AUDIO_COVERAGE_TOLERANCE_SEC = 0.5


def check_music_ducks_under_dialogue(music_lufs: float, dialogue_lufs: float) -> list[str]:
    """Music must sit at least _DUCKING_MIN_HEADROOM_DB below dialogue/
    monologue during overlap (dialogue_lufs is less negative = louder),
    or the line gets buried under the music bed."""
    headroom = dialogue_lufs - music_lufs
    if headroom < _DUCKING_MIN_HEADROOM_DB:
        return [
            f"music ({music_lufs} LUFS) is only {headroom:.1f}dB under "
            f"dialogue ({dialogue_lufs} LUFS), needs >= {_DUCKING_MIN_HEADROOM_DB}dB headroom"
        ]
    return []


def check_audio_covers_full_duration(audio_end_sec: float, video_duration_sec: float) -> list[str]:
    """audio_video_mux.py's mux already auto-pads short audio on mux;
    this is the pre-mux/review-time version of the same check, so a
    hand-assembled clip that skipped that step still gets caught."""
    gap = video_duration_sec - audio_end_sec
    if gap > _AUDIO_COVERAGE_TOLERANCE_SEC:
        return [f"audio ends {gap:.2f}s before the last video frame ({audio_end_sec}s of {video_duration_sec}s)"]
    return []


def check_voices_do_not_mix(shots: list[dict], max_distinct_speakers: int = 2) -> list[str]:
    return cva.check_shot_speaker_complexity(shots, max_distinct_speakers=max_distinct_speakers)


def run_onkyo_review(*, shots, music_lufs=None, dialogue_lufs=None,
                      audio_end_sec=None, video_duration_sec=None) -> dict:
    blockers = []
    blockers += check_voices_do_not_mix(shots)
    if music_lufs is not None and dialogue_lufs is not None:
        blockers += check_music_ducks_under_dialogue(music_lufs, dialogue_lufs)
    if audio_end_sec is not None and video_duration_sec is not None:
        blockers += check_audio_covers_full_duration(audio_end_sec, video_duration_sec)
    return {"approved": not blockers, "blockers": blockers}
