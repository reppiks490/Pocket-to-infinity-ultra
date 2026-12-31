"""Paired study regressions, including optional SciPy parity checks."""

import math
import unittest
from importlib.util import find_spec

if __package__:
    from .paired import analyze
else:
    from paired import analyze


def changes(*values):
    return [{"id": str(i), "before": 0, "after": v} for i, v in enumerate(values)]


class PairedTests(unittest.TestCase):
    def test_confidence_interval_accounts_for_matching(self):
        # Huge between-subject variance, but the three changes are 1, 2, 3.
        rows = [
            {"id": "left", "before": -500, "after": -499},
            {"id": "pivot", "before": 0, "after": 2},
            {"id": "right", "before": 800, "after": 803},
        ]
        result = analyze(rows)
        self.assertEqual(result["n"], 3)
        self.assertEqual(result["before_mean"], 100)
        self.assertEqual(result["after_mean"], 102)
        self.assertEqual(result["mean_delta"], 2)
        self.assertEqual(result["median_delta"], 2)
        self.assertEqual(result["sd_delta"], 1)
        # With df=2, P(-x<T<x)=x/sqrt(2+x*x).
        radius = math.sqrt(2 * 0.95**2 / (1 - 0.95**2)) / math.sqrt(3)
        low, high = result["ci95"]
        self.assertAlmostEqual(low, 2 - radius, places=11)
        self.assertAlmostEqual(high, 2 + radius, places=11)

    def test_sign_test_uses_directions_not_magnitudes_and_drops_ties(self):
        result = analyze(changes(-300, 1, 2, 3, 4, 5, 0, 0))
        self.assertLess(result["mean_delta"], 0)
        self.assertEqual(result["median_delta"], 1.5)
        self.assertEqual(result["increased"], 5)
        self.assertEqual(result["decreased"], 1)
        self.assertEqual(result["ties"], 2)
        # Exactly one or zero heads, or tails, from six fair tosses.
        self.assertEqual(result["sign_p"], 14 / 64)

    def test_sign_test_is_bounded_for_balanced_directions_and_ties(self):
        for values in [[0, 0], [0, 5], [-2, 1], [1, -1, 0, 1]]:
            with self.subTest(values=values):
                self.assertEqual(analyze(changes(*values))["sign_p"], 1)

    def test_no_change_is_not_significance(self):
        result = analyze(changes(0, 0, 0))
        self.assertEqual(result["ci95"], [0, 0])
        self.assertEqual(result["ties"], 3)
        self.assertEqual(result["sign_p"], 1)

    def test_fixed_shift_at_maximum_size_has_small_nonzero_tail(self):
        result = analyze(changes(*([-1_000_000_000] * 500)))
        self.assertEqual(result["sd_delta"], 0)
        self.assertEqual(result["ci95"], [-1_000_000_000, -1_000_000_000])
        self.assertEqual(result["sign_p"], 2 ** -499)

    def test_leave_one_out_flags_a_single_point_reversal(self):
        result = analyze(changes(12, -2, -1))
        self.assertEqual(result["mean_delta"], 3)
        self.assertEqual(result["leave_one_out_mean_range"], [-1.5, 5.5])

    def test_minimum_size_uses_cauchy_interval(self):
        result = analyze(changes(-1, 1))
        low, high = result["ci95"]
        critical = math.tan(0.475 * math.pi)
        self.assertAlmostEqual(low, -critical, places=11)
        self.assertAlmostEqual(high, critical, places=11)
        self.assertEqual(result["leave_one_out_mean_range"], [-1, 1])

    def test_bad_pairs_fail_without_echoing_private_values(self):
        valid = {"id": "private-1", "before": 3, "after": 5}
        bad = [
            None, 3, {}, [], [valid], changes(*range(501)), tuple(changes(1, 2)),
            [valid, 1], [valid, valid], [valid, {**valid, "id": " private-1 "}],
            [valid, {**valid, "id": "b", "extra": 3}],
        ]
        for key in valid:
            bad.append([{k: v for k, v in valid.items() if k != key}, changes(2)[0]])
        for identifier in [0, None, False, "", "\u00a0", "\u200b", "a" * 65, "a\x00b",
                           "a\ud800", "a\uffff", "a\ufffe", "a\nb"]:
            bad.append([valid, {**valid, "id": identifier}])
        for column in ["before", "after"]:
            for value in ["3", True, False, None, [], {}, 10**400, 1_000_000_001,
                          -1_000_000_001, math.nan, math.inf, -math.inf]:
                bad.append([valid, {**valid, "id": "b", column: value}])
        for i, rows in enumerate(bad):
            with self.subTest(case=i):
                with self.assertRaises(ValueError) as error:
                    analyze(rows)
                self.assertNotIn("private-1", str(error.exception))

    def test_inputs_remain_unchanged_at_legal_boundaries(self):
        rows = [
            {"id": "λ" * 64, "before": 1_000_000_000, "after": -1_000_000_000},
            {"id": "=1+1", "before": -1_000_000_000, "after": 1_000_000_000},
        ]
        original = [row.copy() for row in rows]
        result = analyze(rows)
        self.assertEqual(result["mean_delta"], 0)
        self.assertEqual(result["leave_one_out_mean_range"], [-2e9, 2e9])
        self.assertEqual(rows, original)

    def test_small_residual_survives_large_opposite_changes(self):
        rows = changes(1e9, 3e-9, -1e9)
        result = analyze(rows)
        self.assertAlmostEqual(result["mean_delta"], 1e-9, delta=1e-24)
        self.assertEqual(analyze(rows[::-1]), result)
        self.assertEqual(analyze(changes(1e9, 2e-9, 4e-9))["leave_one_out_mean_range"][0],
                         (2e-9 + 4e-9) / 2)

    @unittest.skipUnless(find_spec("scipy"), "SciPy is optional for independent parity")
    def test_scipy_parity_all_supported_sample_sizes(self):
        import numpy as np
        from scipy import stats

        # Each size exercises a different degrees of freedom, with asymmetric
        # signs, ties, and a varying shared offset that unpaired methods miss.
        rng = np.random.default_rng(419)
        for n in range(2, 501):
            with self.subTest(n=n):
                before = rng.integers(-100_000, 100_001, n)
                delta = rng.integers(-7, 8, n) + (n % 15 - 7)
                delta[:2] = [-1, 1]
                after = before + delta
                rows = [{"id": str(i), "before": int(a), "after": int(b)}
                        for i, (a, b) in enumerate(zip(before, after))]
                result = analyze(rows)
                ci = stats.ttest_rel(after, before).confidence_interval()
                expected_p = stats.binomtest(int(sum(delta > 0)), int(np.count_nonzero(delta))).pvalue
                self.assertTrue(math.isclose(result["sign_p"], expected_p, rel_tol=1e-11))
                self.assertAlmostEqual(result["sd_delta"], np.std(delta, ddof=1), places=11)
                self.assertAlmostEqual(result["median_delta"], np.median(delta), places=11)
                for actual, bound in zip(result["ci95"], ci, strict=True):
                    self.assertAlmostEqual(actual, bound, delta=1e-9)
