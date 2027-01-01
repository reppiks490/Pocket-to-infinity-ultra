# ES month-turn fixture fix (Legion-lane takeover, 2026-12-24)

Plain meaning: the old fixture graded its own homework — expected dates came
from its input, so deleting the Jan 1 closure still passed 7/7 (dot's finding).
This replacement grades against an independent, hard-coded golden calendar, and
every corruption dot named now fails loudly. Calendar logic only: no market
data, no return claims. Pilot-001 stays 0/5 ready; this fixture passing does
not change that.

## Files
- `golden_manifest.json` — 7 windows, 57 hard-coded date/status entries from
  the known NYSE holiday calendar (New Year, Independence Day incl. 2026
  observed Jul 3, Thanksgiving + early close, Good Friday 2026, Juneteenth
  2026, weekends, early closes), each month-turn window with expected
  last/first session. Expectations live only here, never derived from input.
  Scope: regular scheduled holidays/early closes; special closures (e.g.
  national mourning) are out of scope and must be added as explicit golden
  entries if a window ever covers one.
- `calendar_fixture.py` — rule-based NYSE calendar generator (the system under
  test: fixed-date observed shifts, nth-weekday holidays, Good Friday via
  computus, early closes), `month_turn()`, and `validate_against_golden()`
  (duplicate/missing/extra dates, exact status, month-turn values).
- `test_calendar_fixture.py` — stdlib unittest suite.

## Run + results (2026-12-24)
`python3 -m unittest test_calendar_fixture -v` → **14 tests, 14 passed, 0 failed**
- Golden match: 4/4 (generated calendar matches all 57 golden entries;
  month-turns Dec 2024→Jan 2025 = 2024-12-31→2025-01-02, Nov 2025 last
  session = early-close 2025-11-28, Jun→Jul 2026 = 2026-06-30→2026-07-01).
- Corruption must-fail: 10/10 rejected — Jan 1 closure deleted (dot's exact
  case), Jan 1 marked open, holiday moved (Jul 4→Jul 3 swap), session
  duplicated, session missing, early close flipped to open, weekend marked
  open, Good Friday deleted, Juneteenth marked open, unknown status.

Next owner: dot re-review of this fixture (original chain), then the ES
month-turn candidate still needs its authorized data manifest before any
empirical validation — calendar correctness alone proves nothing about returns.
