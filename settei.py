# settei.py -- Visual Anchor String format validation (Phase 3 of G-1247,
# studio_knowledge/02_settei_character_rules.md). Pure format checking --
# never generates or invents character descriptions; the user supplies
# the content, this only checks it against the immutable-reuse format.
import re

_HEX_TOKEN_RE = re.compile(r"#[0-9a-fA-F]*")
_VALID_HEX_RE = re.compile(r"^#[0-9a-fA-F]{6}$")

MIN_WORDS = 60
MAX_WORDS = 100


def validate_visual_anchor_string(text: str) -> list[str]:
    errors = []

    word_count = len(text.split())
    if word_count < MIN_WORDS or word_count > MAX_WORDS:
        errors.append(
            f"anchor string has {word_count} words; must be {MIN_WORDS}-{MAX_WORDS} words"
        )

    for token in _HEX_TOKEN_RE.findall(text):
        if not _VALID_HEX_RE.match(token):
            errors.append(f"malformed hex color code: '{token}' (must be exactly 6 hex digits)")

    return errors
