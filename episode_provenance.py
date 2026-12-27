"""Deterministic rights/provenance log for generated anime_studio assets.

Appends one JSON line per generated asset (image/video/audio take) so every
finished episode has a durable record of what tool/model made it, under what
license basis, and at what credit cost -- the record both reviews flagged as
missing (no way to answer "is this actually ours to publish" after the fact).
"""
import json
from datetime import datetime, timezone
from pathlib import Path


def record_asset(path, *, asset_id, kind, tool, model, prompt_hash,
                  license_basis, credits_spent, created_at=None):
    record = {
        "asset_id": asset_id,
        "kind": kind,
        "tool": tool,
        "model": model,
        "prompt_hash": prompt_hash,
        "license_basis": license_basis,
        "credits_spent": credits_spent,
        "created_at": created_at or datetime.now(timezone.utc).isoformat(),
    }
    path = Path(path)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    return record


def load_provenance(path):
    path = Path(path)
    if not path.exists():
        return []
    records = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    return records


def summarize_license_basis(records):
    by_basis = {}
    needs_review = []
    for r in records:
        basis = r.get("license_basis")
        if not basis:
            needs_review.append(r.get("asset_id"))
            continue
        by_basis[basis] = by_basis.get(basis, 0) + 1
    return {"by_basis": by_basis, "needs_review": needs_review}
