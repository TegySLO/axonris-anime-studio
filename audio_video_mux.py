# audio_video_mux.py -- combines a silent-mouth-synced video (Higgsfield
# produces lips moving in time with the dialogue text, no voice audio --
# see shot_spec.validate_dialogue_mode's "silent_mouth_postdub"/
# "tts_generated" convention) with separately-generated TTS speech
# (character_voice_assignment.py) into one finished, dubbed clip.
#
# Video is never re-encoded (-c:v copy): no GPU risk (CLAUDE.md: the AMD
# RX 7800 XT must never do video encoding), and it's the fast path since
# only the audio stream changes.
import json
import re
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

    # Muse 'zadnji krog' review P0-2: a reported duration_mismatch_sec still
    # shipped the sc00 defect (audio ends early) unfixed. Of {fail-closed,
    # auto-pad}, auto-pad is chosen here -- the video is the generated
    # visual (never trimmed), so silence is padded onto the audio up to the
    # real video length instead.
    pad_stage = f",apad=whole_dur={video_duration_sec}" if video_duration_sec is not None else ""

    if audio_clips:
        delayed = []
        for i, clip in enumerate(audio_clips, start=1):
            delay_ms = round(clip.get("onset_sec", 0.0) * 1000)
            delayed.append(f"[{i}:a]adelay={delay_ms}|{delay_ms}[a{i}]")
        if len(audio_clips) > 1:
            mix_inputs = "".join(f"[a{i}]" for i in range(1, len(audio_clips) + 1))
            filter_complex = (";".join(delayed) +
                               f";{mix_inputs}amix=inputs={len(audio_clips)}:dropout_transition=0,"
                               f"{_LOUDNORM}{pad_stage}[aout]")
        else:
            filter_complex = f"{delayed[0]},{_LOUDNORM}{pad_stage}[aout]"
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


def measure_duration_sec(path: str) -> float:
    """ffprobe wrapper -- assemble_scene's own measurement step, so a real
    caller never has to duplicate it (Muse, 2026-12-27: mux_dialogue_audio
    had zero callers in the repo; this is why -- nothing measured the
    durations it needs)."""
    cmd = ["ffprobe", "-v", "error", "-show_entries", "format=duration",
           "-of", "default=noprint_wrappers=1:nokey=1", path]
    result = subprocess.run(cmd, capture_output=True, text=True, creationflags=_NO_WINDOW)
    return float(result.stdout.strip())


def assemble_scene(video_path: str, audio_clips: list[dict], output_path: str) -> dict:
    """The real, self-contained entry point for combining a rendered scene
    clip with its dialogue audio: measures both durations itself (video
    always; the longest audio clip's own end time, onset + its own
    duration, only when there is dialogue) and passes them into
    mux_dialogue_audio so the duration-mismatch check and auto-pad fix
    always run, not only when a caller remembers to measure first."""
    video_duration_sec = measure_duration_sec(video_path)
    audio_duration_sec = None
    if audio_clips:
        audio_duration_sec = max(
            clip.get("onset_sec", 0.0) + measure_duration_sec(clip["path"])
            for clip in audio_clips
        )
    return mux_dialogue_audio(
        video_path, audio_clips, output_path,
        video_duration_sec=video_duration_sec, audio_duration_sec=audio_duration_sec,
    )


def measure_lufs(path: str) -> float:
    """ffmpeg loudnorm analysis pass (print_format=json, no output file)
    -- same filter as the final mix target (_LOUDNORM), run read-only on
    an already-rendered clip so a reviewer/Onkyo gate can check what a
    clip actually measures at, not just what the mux step targeted."""
    cmd = ["ffmpeg", "-i", path, "-af", "loudnorm=print_format=json", "-f", "null", "-"]
    result = subprocess.run(cmd, capture_output=True, text=True, creationflags=_NO_WINDOW)
    stderr = result.stderr
    start = stderr.rfind("{")
    end = stderr.rfind("}") + 1
    if start == -1 or end == 0:
        raise ValueError(f"could not parse loudnorm JSON report for '{path}'")
    data = json.loads(stderr[start:end])
    return float(data["input_i"])


_SILENCE_END_RE = re.compile(r"silence_end:\s*([-\d.]+)")


def detect_onsets_sec(path: str, noise_threshold_db: float = -30.0, min_silence_sec: float = 0.1) -> list[float]:
    """ffmpeg silencedetect -- each silence_end timestamp is where real
    sound activity starts again, i.e. a measured onset. Used to check a
    dialogue/SFX cue's claimed onset_sec against what the rendered clip
    actually contains, not just what the cue data says."""
    cmd = ["ffmpeg", "-i", path, "-af",
           f"silencedetect=noise={noise_threshold_db}dB:d={min_silence_sec}", "-f", "null", "-"]
    result = subprocess.run(cmd, capture_output=True, text=True, creationflags=_NO_WINDOW)
    return [float(m.group(1)) for m in _SILENCE_END_RE.finditer(result.stderr)]
