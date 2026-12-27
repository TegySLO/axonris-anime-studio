"""Deterministic Sakkan (consistency) and Enshutsu (episode-director approval) gates.

Both comparative reviews independently named these as missing studio roles.
Neither needs an LLM call: drift-detection and go/no-go approval are both
mechanical checks over data the pipeline already produces (prompts, budget
estimates, color-leak scans, shot validity flags).
"""


def sakkan_check_identity_consistency(shots, canonical_phrase):
    consistent, drifted, exempt = [], [], []
    for shot in shots:
        if shot.get("pre_reveal"):
            exempt.append(shot["shot_id"])
        elif canonical_phrase in shot.get("prompt", ""):
            consistent.append(shot["shot_id"])
        else:
            drifted.append(shot["shot_id"])
    return {"consistent": consistent, "drifted": drifted, "exempt": exempt}


def enshutsu_approve_for_generation(*, budget_ok, color_leak_shot_ids, invalid_shot_ids):
    blockers = []
    if not budget_ok:
        blockers.append("over budget: estimated cost exceeds available credits")
    for shot_id in color_leak_shot_ids:
        blockers.append(f"color leak detected on rendered pixels: {shot_id}")
    for shot_id in invalid_shot_ids:
        blockers.append(f"shot failed validation: {shot_id}")
    return {"approved": not blockers, "blockers": blockers}
