#!/usr/bin/env python3
"""Tests: golden match + baseline-corruption must-fail cases (dot's requirement).

Run: python3 -m unittest test_calendar_fixture -v   (stdlib only)
Corruptions are applied to a rule-generated calendar; the validator must
reject each one because expectations come from golden_manifest.json only.
"""
import copy
import unittest
from datetime import date

from calendar_fixture import generate_calendar, load_golden, month_turn, validate_against_golden

GOLDEN = load_golden()
BASE = generate_calendar(date(2024, 12, 27), date(2026, 7, 6))


def corrupt(fn):
    cand = copy.deepcopy(BASE)
    fn(cand)
    return validate_against_golden(cand, GOLDEN)


def set_status(cand, d, s):
    for e in cand:
        if e["date"] == d:
            e["status"] = s


class GoldenMatch(unittest.TestCase):
    def test_generated_calendar_matches_golden(self):
        self.assertEqual(validate_against_golden(BASE, GOLDEN), [])

    def test_month_turn_dec2024_jan2025(self):
        self.assertEqual(month_turn(BASE, 2024, 12),
                         {"last_session_of_month": "2024-12-31",
                          "first_session_of_next_month": "2025-01-02"})

    def test_month_turn_nov2025_early_close_counts(self):
        self.assertEqual(month_turn(BASE, 2025, 11)["last_session_of_month"], "2025-11-28")

    def test_month_turn_jun2026_observed_holiday(self):
        self.assertEqual(month_turn(BASE, 2026, 6),
                         {"last_session_of_month": "2026-06-30",
                          "first_session_of_next_month": "2026-07-01"})


class CorruptionMustFail(unittest.TestCase):
    def test_jan1_closure_deleted(self):  # dot's exact example
        errs = corrupt(lambda c: c.remove(next(e for e in c if e["date"] == "2025-01-01")))
        self.assertTrue(any("2025-01-01" in e for e in errs), errs)

    def test_jan1_marked_open(self):
        errs = corrupt(lambda c: set_status(c, "2026-01-01", "open"))
        self.assertTrue(any("2026-01-01" in e for e in errs), errs)

    def test_holiday_moved_jul4_to_jul3(self):
        def fn(c):
            set_status(c, "2025-07-03", "closed_holiday")
            set_status(c, "2025-07-04", "open")
        self.assertTrue(corrupt(fn))

    def test_session_duplicated(self):
        errs = corrupt(lambda c: c.append({"date": "2025-12-31", "status": "open"}))
        self.assertTrue(any("duplicate" in e for e in errs), errs)

    def test_session_missing(self):
        errs = corrupt(lambda c: c.remove(next(e for e in c if e["date"] == "2025-06-30")))
        self.assertTrue(any("2025-06-30" in e for e in errs), errs)

    def test_early_close_flipped_to_open(self):
        self.assertTrue(corrupt(lambda c: set_status(c, "2025-11-28", "open")))

    def test_weekend_marked_open(self):
        self.assertTrue(corrupt(lambda c: set_status(c, "2025-07-05", "open")))

    def test_good_friday_deleted(self):
        errs = corrupt(lambda c: c.remove(next(e for e in c if e["date"] == "2026-04-03")))
        self.assertTrue(any("2026-04-03" in e for e in errs), errs)

    def test_juneteenth_marked_open(self):
        self.assertTrue(corrupt(lambda c: set_status(c, "2026-06-19", "open")))

    def test_unknown_status_rejected(self):
        self.assertTrue(corrupt(lambda c: set_status(c, "2025-12-30", "half_day")))


if __name__ == "__main__":
    unittest.main()
