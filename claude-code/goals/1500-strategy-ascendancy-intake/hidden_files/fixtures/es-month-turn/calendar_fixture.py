#!/usr/bin/env python3
"""ES month-turn session-calendar fixture (calendar logic only; no market data).

Two independent pieces:
1. generate_calendar(): rule-based NYSE session calendar (the system under test).
2. validate_against_golden(): compares a candidate calendar against the
   hard-coded golden_manifest.json. Expected dates/statuses live ONLY in the
   golden file, never derived from the candidate input -- this is the fix for
   the original fixture flaw dot found (deleting the Jan 1 closure from the
   baseline still passed 7/7 because expectations came from the input).
"""
from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
SESSION_STATUSES = {"open", "early_close"}
ALL_STATUSES = SESSION_STATUSES | {"closed_holiday", "closed_weekend"}


def _nth_weekday(year: int, month: int, weekday: int, n: int) -> date:
    d = date(year, month, 1)
    d += timedelta(days=(weekday - d.weekday()) % 7 + 7 * (n - 1))
    return d


def _last_weekday(year: int, month: int, weekday: int) -> date:
    d = date(year + (month == 12), month % 12 + 1, 1) - timedelta(days=1)
    return d - timedelta(days=(d.weekday() - weekday) % 7)


def _observed(d: date) -> date:
    """Fixed-date holiday observed Fri if Sat, Mon if Sun."""
    if d.weekday() == 5:
        return d - timedelta(days=1)
    if d.weekday() == 6:
        return d + timedelta(days=1)
    return d


def _good_friday(year: int) -> date:
    # Anonymous Gregorian computus for Easter Sunday, minus 2 days.
    a, b, c = year % 19, year // 100, year % 100
    d_, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d_ - g + 15) % 30
    i, k = c // 4, c % 4
    l_ = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l_) // 451
    month = (h + l_ - 7 * m + 114) // 31
    day = ((h + l_ - 7 * m + 114) % 31) + 1
    return date(year, month, day) - timedelta(days=2)


def holidays(year: int) -> dict[date, str]:
    fixed = {
        _observed(date(year, 1, 1)): "New Year's Day",
        _observed(date(year, 6, 19)): "Juneteenth National Independence Day",
        _observed(date(year, 7, 4)): "Independence Day",
        _observed(date(year, 12, 25)): "Christmas Day",
    }
    # Jan 1 of next year observed on Dec 31 of this year when Jan 1 is Saturday.
    nxt = _observed(date(year + 1, 1, 1))
    if nxt.year == year:
        fixed[nxt] = "New Year's Day (observed)"
    return {
        **fixed,
        _nth_weekday(year, 1, 0, 3): "Martin Luther King Jr. Day",
        _nth_weekday(year, 2, 0, 3): "Washington's Birthday",
        _good_friday(year): "Good Friday",
        _last_weekday(year, 5, 0): "Memorial Day",
        _nth_weekday(year, 9, 0, 1): "Labor Day",
        _nth_weekday(year, 11, 3, 4): "Thanksgiving Day",
    }


def early_closes(year: int) -> set[date]:
    out = set()
    thanksgiving = _nth_weekday(year, 11, 3, 4)
    out.add(thanksgiving + timedelta(days=1))  # day after Thanksgiving
    for cand in (date(year, 7, 3), date(year, 12, 24)):
        if cand.weekday() < 5 and cand not in holidays(year):
            out.add(cand)
    return out


def status_for(d: date) -> str:
    if d.weekday() >= 5:
        return "closed_weekend"
    if d in holidays(d.year):
        return "closed_holiday"
    if d in early_closes(d.year):
        return "early_close"
    return "open"


def generate_calendar(start: date, end: date) -> list[dict]:
    out, d = [], start
    while d <= end:
        out.append({"date": d.isoformat(), "status": status_for(d)})
        d += timedelta(days=1)
    return out


def month_turn(entries: list[dict], year: int, month: int) -> dict:
    """Last session of (year, month) and first session of the next month."""
    sessions = sorted(e["date"] for e in entries if e["status"] in SESSION_STATUSES)
    last = max((s for s in sessions if s[:7] == f"{year:04d}-{month:02d}"), default=None)
    ny, nm = (year + (month == 12), month % 12 + 1)
    first = min((s for s in sessions if s[:7] == f"{ny:04d}-{nm:02d}"), default=None)
    return {"last_session_of_month": last, "first_session_of_next_month": first}


def load_golden(path: Path = HERE / "golden_manifest.json") -> dict:
    return json.loads(Path(path).read_text())


def validate_against_golden(candidate: list[dict], golden: dict | None = None) -> list[str]:
    """Return error list; empty means candidate exactly matches golden windows.

    Checks, per golden window: no duplicate dates, no missing dates, no extra
    dates inside the window span, exact status per date, and month-turn values.
    Expectations come only from `golden`, never from `candidate`.
    """
    golden = golden or load_golden()
    errors: list[str] = []
    seen: dict[str, str] = {}
    for e in candidate:
        d, s = e.get("date"), e.get("status")
        if s not in ALL_STATUSES:
            errors.append(f"{d}: unknown status {s!r}")
        if d in seen:
            errors.append(f"{d}: duplicate session entry")
        seen[d] = s
    for win in golden["windows"]:
        exp = {e["date"]: e["status"] for e in win["entries"]}
        for d, s in exp.items():
            if d not in seen:
                errors.append(f"[{win['window']}] {d}: missing (expected {s})")
            elif seen[d] != s:
                errors.append(f"[{win['window']}] {d}: status {seen[d]!r} != golden {s!r}")
        lo, hi = min(exp), max(exp)
        for d in seen:
            if lo <= d <= hi and d not in exp:
                errors.append(f"[{win['window']}] {d}: extra date not in golden")
        turn = win.get("expected_month_turn") or {}
        if turn.get("last_session_of_month"):
            y, m = int(turn["last_session_of_month"][:4]), int(turn["last_session_of_month"][5:7])
            got = month_turn(candidate, y, m)
            if got != turn:
                errors.append(f"[{win['window']}] month-turn {got} != golden {turn}")
    return errors
