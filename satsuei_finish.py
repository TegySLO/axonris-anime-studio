# satsuei_finish.py -- Satsuei (撮影, digital photography/compositing)
# finishing pass for the Axonris Anime Factory pipeline. Real anime
# production runs a compositing department (After Effects) between raw
# drawn/generated cuts and the edit: lift the black point off pure black
# into the show's own reserved shadow color, add a soft bloom/halation on
# the show's own reserved glow color, and lay a subtle film grain -- this
# is what keeps raw AI-generated clips from reading as separate flat
# renders instead of one finished film (Sakuga Blog glossary; two
# independent comparative reviews, Muse and Gemini, converged on this as
# the single most-overlooked role, 2026-12-27). Deterministic FFmpeg only
# -- no persona/LLM call, nothing here can hallucinate.
#
# CPU encoding only (CLAUDE.md: AMD RX 7800 XT must never do video
# encoding -- BSOD risk). Output frame rate is locked to anime's own
# cadence: never raise it (60fps interpolation like RIFE/Flowframes
# destroys the on-twos/threes hold, Muse/Gemini both flagged this).
import re
import subprocess

_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
_HEX_RE = re.compile(r"^#[0-9a-fA-F]{6}$")


def _hex_to_unit_rgb(hex_color: str) -> tuple[float, float, float]:
    if not _HEX_RE.match(hex_color):
        raise ValueError(f"not a 6-digit hex color: {hex_color!r}")
    h = hex_color.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def finish_shot(input_path: str, output_path: str, *,
                 black_level_hex: str = "#15100c", bloom_hex: str = "#ff8a3d",
                 grain_strength: int = 4, fps: int = 24) -> dict:
    """One finished shot: black point lifted to black_level_hex, a soft
    bloom on pixels near bloom_hex, subtle grain, re-muxed at a fixed
    anime fps -- never raised by interpolation. Raises ValueError on an
    invalid hex color before any subprocess call (fail before spending a
    render, not after)."""
    r, g, b = _hex_to_unit_rgb(black_level_hex)
    _hex_to_unit_rgb(bloom_hex)  # validate shape; only the raw hex string is used in colorkey
    bloom_token = bloom_hex.lstrip("#").lower()

    vf = (
        f"colorlevels=rimin={r:.4f}:gimin={g:.4f}:bimin={b:.4f},"
        f"split[base][glow_src];"
        f"[glow_src]colorkey=0x{bloom_token}:0.4:0.1,gblur=sigma=4[glow];"
        f"[base][glow]blend=all_mode=screen:all_opacity=0.5,"
        f"noise=alls={grain_strength}:allf=t"
    )
    cmd = [
        "ffmpeg", "-y",
        "-i", input_path,
        "-vf", vf,
        "-r", str(fps),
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
