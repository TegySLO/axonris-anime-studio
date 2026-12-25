# frame_chain.py -- FFmpeg frame-chaining helpers for the Axonris Anime
# Factory pipeline (Phase 2 of G-1247). Implements the two continuity
# techniques from studio_knowledge/05_video_prompt_7slot_spec.md:
#   Type A: extract_last_frame() -- literal last-frame extraction so it
#   can be fed back in as the next shot's start_frame.
#   stitch_shots_cpu_x264() -- joins finished clips. CPU encoding only
# (CLAUDE.md: AMD RX 7800 XT must never do video encoding -- BSOD risk).
import subprocess
import tempfile

_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def extract_last_frame(video_path: str, output_path: str, seek_offset: float = 0.04) -> dict:
    cmd = [
        "ffmpeg", "-y",
        "-sseof", f"-{seek_offset}",
        "-i", video_path,
        "-frames:v", "1",
        output_path,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, creationflags=_NO_WINDOW)
    if result.returncode != 0:
        return {"ok": False, "message": result.stderr}
    return {"ok": True, "message": "", "output_path": output_path}


def stitch_shots_cpu_x264(shot_paths: list[str], output_path: str) -> dict:
    with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
        for shot in shot_paths:
            f.write(f"file '{shot}'\n")
        concat_list_path = f.name

    cmd = [
        "ffmpeg", "-y",
        "-f", "concat", "-safe", "0",
        "-i", concat_list_path,
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "18",
        "-pix_fmt", "yuv420p",
        output_path,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, creationflags=_NO_WINDOW)
    if result.returncode != 0:
        return {"ok": False, "message": result.stderr}
    return {"ok": True, "message": "", "output_path": output_path}
