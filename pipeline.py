# pipeline.py -- Phase 5 of G-1247: one pre-flight check over a full shot
# list (settei Visual Anchor + every ShotSpec) before any generation call
# is made, so a malformed shot is caught for $0, not after spending real
# Higgsfield credits (Blaz: "samo 100 creditsov, zelo malo").
import settei
import shot_spec


def preflight_check_shot_list(visual_anchor: str, shots: list[dict]) -> dict:
    anchor_errors = settei.validate_visual_anchor_string(visual_anchor)

    shot_errors: dict[str, list[str]] = {}
    for shot in shots:
        errors = shot_spec.validate_shot_spec(shot)
        if errors:
            shot_id = shot.get("shot_id") or "<missing shot_id>"
            shot_errors[shot_id] = errors

    return {
        "ok": not anchor_errors and not shot_errors,
        "anchor_errors": anchor_errors,
        "shot_errors": shot_errors,
    }
