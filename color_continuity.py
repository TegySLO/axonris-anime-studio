# color_continuity.py -- GLAS-IN-BARVA-NALOGA-2027-01-01.md: pixel-level
# color drift check between clips. pre_generation_gate.check_color_law
# only inspects PROMPT TEXT for hex codes before generation; this checks
# what actually rendered -- the real gap frame_chain.py's Type A frame
# chaining (literal last-frame feed-forward) doesn't close by itself,
# since the generation model can still drift away from its own seed
# frame. Same ffmpeg-subprocess convention as audio_video_mux.py.
import re
import subprocess

_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

_STAT_RE = re.compile(r"lavfi\.signalstats\.(YAVG|UAVG|VAVG)=([\d.]+)")

# YAVG/UAVG/VAVG are 0-255 per channel; this is a generous default --
# tightened per-project once real footage gives a real baseline.
_MAX_DELTA = 15.0


def measure_frame_color(path: str) -> dict:
    """ffmpeg signalstats analysis on a single frame/image -- average
    Y/U/V channel values, read-only, no output file written."""
    cmd = ["ffmpeg", "-i", path, "-vf", "signalstats,metadata=print",
           "-frames:v", "1", "-f", "null", "-"]
    result = subprocess.run(cmd, capture_output=True, text=True, creationflags=_NO_WINDOW)
    combined = (result.stdout or "") + (result.stderr or "")
    matches = dict(_STAT_RE.findall(combined))
    if not matches:
        raise ValueError(f"could not parse signalstats output for '{path}'")
    return {key: float(value) for key, value in matches.items()}


def check_color_drift(prev_color: dict, next_color: dict, max_delta: float = _MAX_DELTA) -> list[str]:
    errors = []
    for channel in ("YAVG", "UAVG", "VAVG"):
        delta = abs(next_color.get(channel, 0.0) - prev_color.get(channel, 0.0))
        if delta > max_delta:
            errors.append(f"{channel} jumped by {delta:.1f} (>{max_delta}) between clips")
    return errors


def check_clip_chain_color_continuity(clip_paths: list[str], max_delta: float = _MAX_DELTA) -> list[str]:
    """Measures the last frame of each clip against the first frame of
    the next, for every adjacent pair in a stitched chain -- the real
    end-to-end version of check_color_drift."""
    errors = []
    for prev_path, next_path in zip(clip_paths, clip_paths[1:]):
        prev_color = measure_frame_color(prev_path)
        next_color = measure_frame_color(next_path)
        for err in check_color_drift(prev_color, next_color, max_delta=max_delta):
            errors.append(f"{err} (between '{prev_path}' and '{next_path}')")
    return errors
