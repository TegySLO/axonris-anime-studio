# credit_budget.py -- deterministic Higgsfield credit budget gate. Two
# independent comparative reviews (Muse and Gemini, 2026-12-27) both
# named this the #1 "do now" item: at a small credit balance, retries
# count, and nothing in the pipeline stopped a user from spending
# everything on an unusable Scene 1 before a single finished second
# existed (Muse: "~100 credits cannot produce an episode once retries
# count -- biggest risk: spending everything on unusable Scene 1 takes
# with no publishable unit"). Pure arithmetic against the platform's own
# quoted rate -- no LLM call, no network call, nothing here can
# hallucinate a budget that isn't real. The caller is responsible for
# comparing the quote Higgsfield itself shows at generation time against
# this estimate before approving spend (R-PLAT-COST-01, prior reports).
#
# takes_per_shot default of 2 is a documented, conservative assumption
# (first take + one retake) -- NOT a guarantee Higgsfield only ever needs
# two; it mirrors this pipeline's own "at most one self-correction retry"
# convention for LLM calls (scene_pipeline._ask), chosen for consistency,
# not because the two numbers are otherwise related.
DEFAULT_TAKES_PER_SHOT = 2


def estimate_shot_cost(duration_sec: float, rate_cr_per_sec: float,
                        takes: int = DEFAULT_TAKES_PER_SHOT) -> float:
    return duration_sec * rate_cr_per_sec * takes


def estimate_episode_cost(shots: list[dict], rate_cr_per_sec: float,
                           takes_per_shot: int = DEFAULT_TAKES_PER_SHOT) -> dict:
    """shots: dicts with at least 'shot_id' and 'duration_sec' (the real
    ShotSpec dicts scene_pipeline.py already produces). Returns the total
    and a per-shot breakdown keyed by shot_id, for a human to see exactly
    which shots are expensive before approving spend."""
    per_shot = {s["shot_id"]: estimate_shot_cost(s["duration_sec"], rate_cr_per_sec, takes_per_shot)
                for s in shots}
    return {"total_credits": sum(per_shot.values()), "per_shot": per_shot}


def check_budget(estimated_total: float, available_balance: float) -> dict:
    shortfall = max(0.0, estimated_total - available_balance)
    return {"ok": shortfall == 0, "shortfall": shortfall}


def cost_per_finished_second(spent_credits: float, finished_seconds: float) -> float | None:
    """None, not a ZeroDivisionError or an infinite cost, when nothing is
    finished yet -- a caller logging this per episode should skip the
    line, not crash the run or log a meaningless number."""
    if finished_seconds == 0:
        return None
    return spent_credits / finished_seconds
