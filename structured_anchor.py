# structured_anchor.py -- replaces prose sentence-trimming with separate
# fields, closing POST-SYNC-STORY-AUDIT.md's pre_reveal bug class by
# construction (P1 identity loss, P2 trait-without-hex leak, P3 silent
# no-op on missing config, P5 sentence-splitter fragility): there is no
# text to split, so there is nothing to split wrong.
#
# NOT YET wired into settei.py/scene_pipeline.py's live Visual Anchor
# string -- that is a real data-contract change to two already-live,
# tested files and is its own next increment, not bundled in here.
from __future__ import annotations

_VALID_REVEAL_STATES = ("pre_reveal", "revealed")


def build_anchor(base_identity: list[str], reveal_traits: dict[str, str]) -> dict:
    return {"base_identity": list(base_identity), "reveal_traits": dict(reveal_traits)}


def render_anchor_text(anchor: dict, reveal_state: str) -> str:
    if reveal_state not in _VALID_REVEAL_STATES:
        raise ValueError(f"unknown reveal state {reveal_state!r} -- must be one of {_VALID_REVEAL_STATES}")

    sentences = list(anchor["base_identity"])
    if reveal_state == "revealed":
        sentences.extend(anchor["reveal_traits"].values())
    elif not anchor["reveal_traits"]:
        raise ValueError(
            "pre_reveal requested but no reveal_traits are configured on this anchor -- "
            "Settei must mark which trait is reveal-only before a shot can be pre_reveal "
            "(POST-SYNC P3: an unconfigured exclude list must never silently pass or silently drop everything)"
        )
    return ", ".join(s.strip().rstrip(".") for s in sentences) + "."
