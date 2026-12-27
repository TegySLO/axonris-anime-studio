# vision_qc.py -- deterministic post-generation visual QC gate (Dōga/
# Satsuei Kensa, 画面検査). The pipeline's own validators (shot_spec.py)
# only check the TEXT fed to a generator -- once a clip comes back, the
# pipeline is blind to the actual pixels. A pre_reveal shot can leak the
# story's reserved reveal color into the finished frame and nothing would
# notice before an expensive 1080p finalisation (Muse's P4 finding;
# independently flagged again by two separate comparative reviews,
# 2026-12-27). This is deterministic FFmpeg + OpenCV, no LLM/vision-model
# call -- nothing here can hallucinate a pass.
import re
import subprocess

import cv2
import numpy as np

_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
_HEX_RE = re.compile(r"^#[0-9a-fA-F]{6}$")
# A handful of stray pixels (noise, anti-aliasing at a shape edge) is not
# a real leak -- only flag a color that actually covers a visible area.
_LEAK_PIXEL_THRESHOLD = 25
_COLOR_DISTANCE_TOLERANCE = 20


def build_contact_sheet(video_path: str, output_path: str, grid: tuple[int, int] = (3, 3)) -> dict:
    """One evenly-sampled still, grid[0]*grid[1] frames tiled into a
    single image -- cheap to look at (or feed to a single VLM check)
    before spending an expensive finalisation render."""
    cols, rows = grid
    n = cols * rows
    vf = f"select='not(mod(n\\,{n}))',scale=320:-1,tile={cols}x{rows}"
    cmd = [
        "ffmpeg", "-y",
        "-i", video_path,
        "-vf", vf,
        "-frames:v", "1",
        output_path,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, creationflags=_NO_WINDOW)
    if result.returncode != 0:
        return {"ok": False, "message": result.stderr}
    return {"ok": True, "message": "", "output_path": output_path}


def check_for_excluded_colors(image_path: str, excluded_hex: "frozenset[str] | set[str]") -> dict:
    """Scans a frame for any excluded (reveal-only) color -- the same
    canon rule shot_spec.py enforces on the PROMPT TEXT, checked here
    against the actual rendered PIXELS. A few stray pixels (compression
    noise, anti-aliasing) are not a leak; a visible area of the color is."""
    frame = cv2.imread(image_path)
    if frame is None:
        return {"ok": False, "message": f"image could not be read: {image_path}", "leaked_colors": []}

    leaked = []
    for hex_color in sorted(excluded_hex):
        if not _HEX_RE.match(hex_color):
            raise ValueError(f"not a 6-digit hex color: {hex_color!r}")
        h = hex_color.lstrip("#")
        r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
        target_bgr = np.array([b, g, r], dtype=np.int16)
        distance = np.linalg.norm(frame.astype(np.int16) - target_bgr, axis=2)
        matching_pixels = int(np.count_nonzero(distance <= _COLOR_DISTANCE_TOLERANCE))
        if matching_pixels >= _LEAK_PIXEL_THRESHOLD:
            leaked.append(hex_color)

    return {"ok": not leaked, "message": "", "leaked_colors": leaked}
