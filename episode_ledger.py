# episode_ledger.py -- ANALIZA-LOGICNE-VRZELI-2026-12-31.md section A +
# GLOBOKA-ANALIZA-MANGA-MONOLOG-TEMPO section 8: one place for character/
# prop/location state, reveal state per shot, and canon/invented/
# placeholder tagging, read before and updated after every scene.
#
# Confirmed by both Claude's and Muse's independent "next phase" lists as
# the priority after the review-gates proof (ODGOVOR-CLAUDE.md /
# ODGOVOR-MUSE-NA-CLAUDE-2027-01-01.md), and by Yugi's own decision to
# fix pre_reveal via this ledger's reveal_state rather than POST-SYNC's
# standalone structured-field proposal.
from __future__ import annotations

import re

_VALID_CANON_STATUSES = ("canon", "invented", "placeholder")
_VALID_REVEAL_STATES = ("pre_reveal", "revealed")

# CASOVNI-MODEL-2027-01-02.md (Muse): the real bug found was a "dom" block
# showing the wrong clock, and a ramen-eating action squeezed into 2
# minutes. Minimum realistic minutes per action keyword -- deliberately
# small and literal to what the report actually flagged, not a general
# real-world-physics simulator.
_MIN_ACTION_DURATION_MIN = {
    "ramen": 5,
    "je ": 5,  # "je ramen" / generic eating
}

_CLOCK_RE = re.compile(r"\b([01]\d|2[0-3]):([0-5]\d)\b")


def new_ledger() -> dict:
    return {"characters": {}, "canon": {}, "reveal_log": [], "world": {}}


def update_character_state(ledger: dict, character_id: str, **fields) -> None:
    ledger["characters"].setdefault(character_id, {}).update(fields)


def get_character_state(ledger: dict, character_id: str) -> dict:
    return dict(ledger["characters"].get(character_id, {}))


def check_prop_continuity(ledger: dict, shot: dict) -> list[str]:
    """A prop named in expected_held_props must actually be in the
    character's held_props at this point in the ledger -- ANALIZA-LOGICNE-
    VRZELI #22: "rekvizit v roki ostane v roki, dokler ga kader ne odloži."""
    character_id = shot.get("character_id")
    held = set(get_character_state(ledger, character_id).get("held_props") or [])
    missing = [p for p in shot.get("expected_held_props") or [] if p not in held]
    return [
        f"shot {shot.get('shot_id', '<missing shot_id>')} expects {character_id} to hold {p!r}, "
        f"but the ledger has no record of it being picked up"
        for p in missing
    ]


def tag_canon_status(ledger: dict, element_id: str, status: str, *, allow_promotion: bool = False) -> None:
    if status not in _VALID_CANON_STATUSES:
        raise ValueError(f"unknown canon status {status!r} -- must be one of {_VALID_CANON_STATUSES}")
    current = ledger["canon"].get(element_id)
    if current == "invented" and status == "canon" and not allow_promotion:
        raise ValueError(
            f"{element_id!r} is tagged 'invented' and cannot silently become 'canon' -- "
            f"pass allow_promotion=True if this is a deliberate, reviewed promotion"
        )
    ledger["canon"][element_id] = status


def get_canon_status(ledger: dict, element_id: str) -> str | None:
    return ledger["canon"].get(element_id)


def set_reveal_state(ledger: dict, shot_id: str, state: str, *, after_shot_id: str | None = None) -> None:
    if state not in _VALID_REVEAL_STATES:
        raise ValueError(f"unknown reveal state {state!r} -- must be one of {_VALID_REVEAL_STATES}")
    if after_shot_id is not None:
        prior_states = [s for sid, s in ledger["reveal_log"] if sid == after_shot_id]
        if prior_states and prior_states[-1] == "revealed" and state == "pre_reveal":
            raise ValueError(
                f"shot {shot_id} would be pre_reveal AFTER shot {after_shot_id} already revealed -- "
                f"a character cannot un-gain something later in the sequence (POST-SYNC P7)"
            )
    ledger["reveal_log"].append((shot_id, state))


def get_reveal_state(ledger: dict, shot_id: str) -> str:
    states = [s for sid, s in ledger["reveal_log"] if sid == shot_id]
    return states[-1] if states else "revealed"


def update_world_state(ledger: dict, **fields) -> None:
    ledger["world"].update(fields)


def get_world_state(ledger: dict) -> dict:
    return dict(ledger["world"])


def parse_clock(clock_str: str) -> int:
    """'02:30' -> 150 minutes since midnight."""
    hours, minutes = clock_str.split(":")
    return int(hours) * 60 + int(minutes)


def check_clock_progresses(blocks: list[dict]) -> list[str]:
    """Real wall-clock version of check_time_progresses -- blocks carry a
    'clock' field ('HH:MM') instead of a relative time_min offset."""
    errors = []
    for prev, cur in zip(blocks, blocks[1:]):
        if parse_clock(cur.get("clock", "00:00")) < parse_clock(prev.get("clock", "00:00")):
            errors.append(
                f"{cur.get('location', '<unknown>')} (clock={cur.get('clock')}) comes after "
                f"{prev.get('location', '<unknown>')} (clock={prev.get('clock')}) but its clock is earlier"
            )
    return errors


def check_minimum_action_duration(blocks: list[dict]) -> list[str]:
    """CASOVNI-MODEL-2027-01-02.md: an action matching a known keyword
    (e.g. eating ramen) must get at least its realistic minimum duration
    before the next block's clock time -- a block squeezed into 2 minutes
    for something that takes longer is the 'ramen logika' bug the report
    found."""
    errors = []
    for prev, cur in zip(blocks, blocks[1:]):
        action = (prev.get("action") or "").lower()
        for keyword, min_minutes in _MIN_ACTION_DURATION_MIN.items():
            if keyword not in action:
                continue
            elapsed = parse_clock(cur.get("clock", "00:00")) - parse_clock(prev.get("clock", "00:00"))
            if elapsed < min_minutes:
                errors.append(
                    f"action {prev.get('action')!r} at {prev.get('location', '<unknown>')} "
                    f"({prev.get('clock')}) only got {elapsed} minute(s) before the next block "
                    f"({cur.get('clock')}) -- needs at least {min_minutes}"
                )
            break
    return errors


def check_clock_matches_ledger(shot: dict, expected_clock: str) -> list[str]:
    """'ura v referenci': a clock actually drawn or mentioned in the shot's
    prompt must agree with the ledger's real clock for that block."""
    match = _CLOCK_RE.search(shot.get("prompt") or "")
    if not match or match.group(0) == expected_clock:
        return []
    shot_id = shot.get("shot_id") or "<missing shot_id>"
    return [
        f"shot {shot_id} displays clock {match.group(0)} but the ledger's block clock is "
        f"{expected_clock} -- the reference/prompt clock must agree with the real timeline"
    ]


def check_time_progresses(sequence: list[dict]) -> list[str]:
    """GLOBOKA-ANALIZA-NADZOR-LOGIKA-2027-01-01.md: kontinuiteta pisarna->
    pot->dom->igra->smrt -- time across a location sequence must never run
    backward."""
    errors = []
    for prev, cur in zip(sequence, sequence[1:]):
        if cur.get("time_min", 0) < prev.get("time_min", 0):
            errors.append(
                f"{cur.get('location', '<unknown>')} (t={cur.get('time_min')}) comes after "
                f"{prev.get('location', '<unknown>')} (t={prev.get('time_min')}) but its time is earlier"
            )
    return errors
