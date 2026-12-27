# audio_video_mux.py -- combines a silent-mouth-synced video (Higgsfield
# produces lips moving in time with the dialogue text, no voice audio --
# see shot_spec.validate_dialogue_mode's "silent_mouth_postdub"/
# "tts_generated" convention) with separately-generated TTS speech
# (character_voice_assignment.py) into one finished, dubbed clip.
#
# Video is never re-encoded (-c:v copy): no GPU risk (CLAUDE.md: the AMD
# RX 7800 XT must never do video encoding), and it's the fast path since
# only the audio stream changes.
import subprocess

_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


# Muse pixel review of sc00_FINAL.mp4, 2026-12-27: shipped mux measured -17.4
# LUFS integrated against doc 06's own -14 LUFS target for this production.
_LOUDNORM = "loudnorm=I=-14:TP=-1.5:LRA=11"

# A duration gap under this is normal trailing-silence/room-tone slack, not a
# real sync bug worth flagging.
_DURATION_TOLERANCE_SEC = 0.5


def mux_dialogue_audio(video_path: str, audio_clips: list[dict], output_path: str, *,
                        video_duration_sec: float | None = None,
                        audio_duration_sec: float | None = None) -> dict:
    """audio_clips: [{"path": "<wav/mp3>", "onset_sec": <float>}, ...], one
    per dialogue line already generated via character_voice_assignment.py
    + Higgsfield generate_audio. Clips are delayed to their onset and
    mixed together, not just concatenated -- more than one speaker in a
    shot (shot_spec/character_voice_assignment's own speaker-complexity
    check already caps this at 2) can overlap correctly.

    video_duration_sec/audio_duration_sec: optional, caller-measured (e.g.
    via ffprobe) full-track durations -- when both are given and differ by
    more than _DURATION_TOLERANCE_SEC, the result carries
    "duration_mismatch_sec" instead of the gap silently shipping (Muse,
    2026-12-27: the shipped file's audio ended 1.69s before the video with
    nothing catching it)."""
    cmd = ["ffmpeg", "-y", "-i", video_path]
    for clip in audio_clips:
        cmd += ["-i", clip["path"]]

    if audio_clips:
        delayed = []
        for i, clip in enumerate(audio_clips, start=1):
            delay_ms = round(clip.get("onset_sec", 0.0) * 1000)
            delayed.append(f"[{i}:a]adelay={delay_ms}|{delay_ms}[a{i}]")
        if len(audio_clips) > 1:
            mix_inputs = "".join(f"[a{i}]" for i in range(1, len(audio_clips) + 1))
            filter_complex = (";".join(delayed) +
                               f";{mix_inputs}amix=inputs={len(audio_clips)}:dropout_transition=0,"
                               f"{_LOUDNORM}[aout]")
        else:
            filter_complex = f"{delayed[0]},{_LOUDNORM}[aout]"
        audio_map = "[aout]"
        cmd += ["-filter_complex", filter_complex, "-map", "0:v", "-map", audio_map]
    else:
        cmd += ["-map", "0:v"]

    cmd += ["-c:v", "copy", "-c:a", "aac", output_path]

    result = subprocess.run(cmd, capture_output=True, text=True, creationflags=_NO_WINDOW)
    if result.returncode != 0:
        return {"ok": False, "message": result.stderr}
    out = {"ok": True, "message": ""}
    if video_duration_sec is not None and audio_duration_sec is not None:
        gap = abs(video_duration_sec - audio_duration_sec)
        if gap > _DURATION_TOLERANCE_SEC:
            out["duration_mismatch_sec"] = gap
    return out
