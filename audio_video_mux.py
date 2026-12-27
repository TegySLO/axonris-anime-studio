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


def mux_dialogue_audio(video_path: str, audio_clips: list[dict], output_path: str) -> dict:
    """audio_clips: [{"path": "<wav/mp3>", "onset_sec": <float>}, ...], one
    per dialogue line already generated via character_voice_assignment.py
    + Higgsfield generate_audio. Clips are delayed to their onset and
    mixed together, not just concatenated -- more than one speaker in a
    shot (shot_spec/character_voice_assignment's own speaker-complexity
    check already caps this at 2) can overlap correctly."""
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
            filter_complex = ";".join(delayed) + f";{mix_inputs}amix=inputs={len(audio_clips)}:dropout_transition=0[aout]"
            audio_map = "[aout]"
        else:
            filter_complex = delayed[0]
            audio_map = "[a1]"
        cmd += ["-filter_complex", filter_complex, "-map", "0:v", "-map", audio_map]
    else:
        cmd += ["-map", "0:v"]

    cmd += ["-c:v", "copy", "-c:a", "aac", output_path]

    result = subprocess.run(cmd, capture_output=True, text=True, creationflags=_NO_WINDOW)
    if result.returncode != 0:
        return {"ok": False, "message": result.stderr}
    return {"ok": True, "message": ""}
