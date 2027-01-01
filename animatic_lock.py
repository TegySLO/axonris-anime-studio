# animatic_lock.py -- GLOBOKA-ANALIZA section 5+11 (Henshu), acceptance test 4.
#
# Shot/beat duration must come FROM the measured audio (line + breath +
# reaction), never from a metronome of equal lengths -- the real bug this
# closes is literally "3x4.0s" showing up as a scene's shot durations.
# Call audio_video_mux.measure_duration_sec() on the real files to get the
# numbers this takes; kept as pure arithmetic here so it's testable
# without touching ffmpeg.
from __future__ import annotations


def check_animatic_matches_audio(video_duration_sec: float, audio_duration_sec: float, tolerance_sec: float = 0.1) -> list[str]:
    diff = video_duration_sec - audio_duration_sec
    if abs(diff) <= tolerance_sec:
        return []
    if diff > 0:
        return [f"video is {diff:.2f}s longer than the measured audio -- silent tail at the end"]
    return [f"audio is {-diff:.2f}s longer than the video -- dialogue gets cut off"]


def check_beat_durations_against_measured_audio(beats: list[dict], tolerance_sec: float = 0.3) -> list[str]:
    errors = []
    for beat in beats:
        diff = beat.get("duration_sec", 0) - beat.get("measured_audio_sec", 0)
        if abs(diff) > tolerance_sec:
            errors.append(
                f"beat {beat.get('beat_id', '<missing beat_id>')} duration ({beat.get('duration_sec')}s) "
                f"doesn't match its measured audio ({beat.get('measured_audio_sec')}s) -- set duration from the audio pre-lay"
            )
    return errors
