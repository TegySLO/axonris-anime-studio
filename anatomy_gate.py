# anatomy_gate.py -- ANATOMIJA-ROK-DODATEK-ZA-CLAUDE-2027-01-02.md, P0
# rules 3-4: mechanical parts only (declared hand metadata + frame-edge
# composition rule). Real pixel-level hand counting on a reference image
# is NOT implemented here -- that needs an actual vision-model call, not
# deterministic code, and is left out deliberately (see ODGOVOR-CLAUDE-6).


def check_hands_declared(shot: dict) -> list[str]:
    shot_id = shot.get("shot_id") or "<missing shot_id>"
    errors = []
    for side in ("left_hand", "right_hand"):
        hand = shot.get(side)
        if hand is None:
            errors.append(f"shot '{shot_id}' has no {side} field declared")
            continue
        if hand.get("hidden"):
            continue
        if not hand.get("task"):
            errors.append(f"shot '{shot_id}' {side} has no task declared (and is not marked hidden)")
    return errors


def check_hand_frame_composition(shot: dict) -> list[str]:
    shot_id = shot.get("shot_id") or "<missing shot_id>"
    errors = []
    for side in ("left_hand", "right_hand"):
        hand = shot.get(side)
        if not hand:
            continue
        if hand.get("position") == "frame_edge" and not hand.get("shoulder_visible"):
            errors.append(
                f"shot '{shot_id}' {side} is at the frame_edge without a visible shoulder -- "
                f"an active hand must be fully in frame with a visible shoulder/sleeve"
            )
    return errors


def run_anatomy_review(shot: dict) -> dict:
    blockers = check_hands_declared(shot) + check_hand_frame_composition(shot)
    return {"approved": not blockers, "blockers": blockers}
