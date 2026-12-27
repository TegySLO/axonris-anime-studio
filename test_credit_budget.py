# test_credit_budget.py -- TDD for the deterministic Higgsfield credit
# budget gate. Muse and Gemini's comparative reviews both independently
# named this the #1 "do now" item: at ~100 credits on hand, retries count
# and nothing in the pipeline stopped a user from spending everything on
# an unusable Scene 1 before a single finished second existed. This is
# pure arithmetic against the platform's own quoted rate -- no LLM call,
# no network call, nothing here can hallucinate a budget that isn't real.
import unittest

import credit_budget


class TestEstimateShotCost(unittest.TestCase):
    def test_multiplies_duration_by_rate_by_takes(self):
        cost = credit_budget.estimate_shot_cost(duration_sec=4, rate_cr_per_sec=2.5, takes=2)
        self.assertEqual(cost, 4 * 2.5 * 2)

    def test_default_takes_is_two(self):
        # 2 is the documented conservative assumption (Gemini D3): first
        # take + one retake, matching this pipeline's own "at most one
        # self-correction retry" convention for LLM calls.
        cost = credit_budget.estimate_shot_cost(duration_sec=4, rate_cr_per_sec=2.5)
        self.assertEqual(cost, 4 * 2.5 * 2)


class TestEstimateEpisodeCost(unittest.TestCase):
    def test_sums_every_shot_and_reports_the_per_shot_breakdown(self):
        shots = [{"shot_id": "sc01_sh01", "duration_sec": 4}, {"shot_id": "sc01_sh02", "duration_sec": 3}]
        result = credit_budget.estimate_episode_cost(shots, rate_cr_per_sec=2.5, takes_per_shot=2)
        self.assertEqual(result["total_credits"], 4 * 2.5 * 2 + 3 * 2.5 * 2)
        self.assertEqual(result["per_shot"]["sc01_sh01"], 4 * 2.5 * 2)
        self.assertEqual(result["per_shot"]["sc01_sh02"], 3 * 2.5 * 2)

    def test_an_empty_shot_list_costs_nothing(self):
        result = credit_budget.estimate_episode_cost([], rate_cr_per_sec=2.5)
        self.assertEqual(result["total_credits"], 0)
        self.assertEqual(result["per_shot"], {})


class TestCheckBudget(unittest.TestCase):
    def test_a_cost_within_balance_is_ok(self):
        result = credit_budget.check_budget(estimated_total=80, available_balance=100)
        self.assertTrue(result["ok"])
        self.assertEqual(result["shortfall"], 0)

    def test_a_cost_over_balance_is_blocked_with_the_exact_shortfall(self):
        result = credit_budget.check_budget(estimated_total=130, available_balance=100)
        self.assertFalse(result["ok"])
        self.assertEqual(result["shortfall"], 30)

    def test_a_cost_exactly_equal_to_balance_is_ok(self):
        result = credit_budget.check_budget(estimated_total=100, available_balance=100)
        self.assertTrue(result["ok"])


class TestCostPerFinishedSecond(unittest.TestCase):
    def test_divides_spent_credits_by_finished_seconds(self):
        self.assertEqual(credit_budget.cost_per_finished_second(spent_credits=120, finished_seconds=8), 15)

    def test_zero_finished_seconds_does_not_divide_by_zero(self):
        result = credit_budget.cost_per_finished_second(spent_credits=50, finished_seconds=0)
        self.assertIsNone(result)
