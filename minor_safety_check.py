"""Deterministic minor-lead safety scan.

A youthful-looking lead (e.g. a twelve-year-old protagonist) combined with
blood/gore content can trigger YouTube's Misleading/Inappropriate for
Families Child Safety policy. This is a keyword-level, deterministic
pre-flight scan -- it is NOT a substitute for your own mandatory human
sign-off before publishing (that decision stays yours, never automated
away), only a way to make sure no flagged shot reaches you unlabeled.
"""
import re

_MINOR_TERMS = (
    "twelve-year-old", "eleven-year-old", "ten-year-old", "thirteen-year-old",
    "child", "kid",
)
_GRAPHIC_TERMS = (
    "blood", "gore", "wound", "severed", "corpse", "stab", "slit", "bleeding",
)

_WORD_RE_CACHE = {}


def _contains_term(text, term):
    if term not in _WORD_RE_CACHE:
        _WORD_RE_CACHE[term] = re.compile(r"\b" + re.escape(term) + r"\b", re.IGNORECASE)
    return bool(_WORD_RE_CACHE[term].search(text))


def scan_shot_for_minor_safety_risk(prompt_text):
    minor_hits = [t for t in _MINOR_TERMS if _contains_term(prompt_text, t)]
    graphic_hits = [t for t in _GRAPHIC_TERMS if _contains_term(prompt_text, t)]
    flagged = bool(minor_hits and graphic_hits)
    return {"flagged": flagged, "minor_terms_found": minor_hits, "graphic_terms_found": graphic_hits}


def scan_shots_for_minor_safety_risk(shots):
    flagged_shot_ids = []
    for shot in shots:
        result = scan_shot_for_minor_safety_risk(shot.get("prompt", ""))
        if result["flagged"]:
            flagged_shot_ids.append(shot["shot_id"])
    return {
        "flagged_shot_ids": flagged_shot_ids,
        "requires_human_signoff": bool(flagged_shot_ids),
    }
