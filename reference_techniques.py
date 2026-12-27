"""Deterministic reference-technique extraction and injection.

Turns a one-off transcript comparison into a repeatable mechanism: parse a
timestamped transcript, compute real craft metrics over a beat window, load
approved rules from a JSONL library, and select/format a token-capped subset
for persona-prompt injection (mirrors lessons_learned.py's precedent).
"""
from __future__ import annotations

import json
import re
import statistics

_LINE_RE = re.compile(
    r"^\[\s*([\d.]+)\s*->\s*([\d.]+)\]\s*\([\d.]+s\)\s*(.+)$"
)


def parse_transcript(path):
    """Parse a `[start -> end] (dur s) text` timestamped transcript file.

    Returns a list of (start_float, end_float, text_str) tuples. Blank or
    malformed lines are ignored.
    """
    results = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            m = _LINE_RE.match(line)
            if not m:
                continue
            start, end, text = m.groups()
            results.append((float(start), float(end), text.strip()))
    return results


def extract_coldopen_metrics(path, window_start_sec, system_voice_pattern,
                              fragment_word_max=6):
    """Compute deterministic craft metrics over lines at/after window_start_sec.

    Raises ValueError if no lines fall in the window (not a silent zero).
    """
    lines = parse_transcript(path)
    window = [(s, e, t) for (s, e, t) in lines if s >= window_start_sec]
    if not window:
        raise ValueError(
            f"no transcript lines at/after window_start_sec={window_start_sec}"
        )

    pattern = re.compile(system_voice_pattern, re.IGNORECASE)
    n_lines = len(window)
    word_counts = [len(t.split()) for (_, _, t) in window]
    median_line_words = statistics.median(word_counts)
    fragment_ratio = sum(
        1 for wc in word_counts if wc <= fragment_word_max
    ) / n_lines

    speakers = ["system" if pattern.search(t) else "protagonist"
                for (_, _, t) in window]
    max_consecutive = 1
    current = 1
    for i in range(1, len(speakers)):
        if speakers[i] == speakers[i - 1]:
            current += 1
            max_consecutive = max(max_consecutive, current)
        else:
            current = 1

    first_system_within = None
    window_start_time = window[0][0]
    for (s, _, t) in window:
        if pattern.search(t):
            first_system_within = s - window_start_time
            break

    return {
        "n_lines": n_lines,
        "median_line_words": median_line_words,
        "fragment_ratio": fragment_ratio,
        "max_consecutive_same_speaker_lines": max_consecutive,
        "first_system_line_within_sec": first_system_within,
    }


def load_rules(path):
    """Load one JSON rule object per line from a .jsonl file."""
    rules = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            rules.append(json.loads(line))
    return rules


def _estimate_tokens(rule):
    return len(json.dumps(rule)) / 4


def select_rules_for_injection(rules, persona, scene_tags, max_rules=5,
                                max_tokens=600):
    """Filter/sort/cap approved rules for prompt injection.

    Filters to status=="approved", persona in rule["personas"], and tag
    overlap with rule["applies_when"]["tags"]. Prefers confidence
    "corroborated" over "single_reference". Respects max_rules and
    max_tokens (estimated via len(json.dumps(rule))/4).
    """
    scene_tags_set = set(scene_tags)
    candidates = []
    for rule in rules:
        if rule.get("status") != "approved":
            continue
        if persona not in rule.get("personas", []):
            continue
        applies_when = rule.get("applies_when", {})
        rule_tags = set(applies_when.get("tags", []))
        if not (rule_tags & scene_tags_set):
            continue
        candidates.append(rule)

    confidence_rank = {"corroborated": 0, "single_reference": 1}
    candidates.sort(key=lambda r: confidence_rank.get(r.get("confidence"), 2))

    selected = []
    tokens_used = 0
    for rule in candidates:
        if len(selected) >= max_rules:
            break
        cost = _estimate_tokens(rule)
        if tokens_used + cost > max_tokens:
            continue
        selected.append(rule)
        tokens_used += cost
    return selected


def format_rules_for_prompt(rules):
    """Format selected rules as a prompt-injectable string citing id/pattern/anti_pattern."""
    if not rules:
        return ""
    lines = []
    for rule in rules:
        lines.append(
            f"[{rule.get('id')}] pattern: {rule.get('pattern')} | "
            f"anti_pattern: {rule.get('anti_pattern')}"
        )
    return "\n".join(lines)
