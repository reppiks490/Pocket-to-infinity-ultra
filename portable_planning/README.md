# Native date and project planning

Six first-party fixed data-only operations, with Python 3.12 standard library.
No personal calendars, scheduling, external actions, arbitrary file loading,
network access, or task dispatch.

- calendar.timezone_convert: nine fixed IANA zones. Caller supplies an exact
  local timestamp with seconds; nonexistent local times are refused and a
  repeated time requires explicit 0/1 fold. Installed timezone data is required;
  tests used the installed 2026c system database, not a universal version pin.
- calendar.business_days: inclusive interval with explicit weekday indices
  (Monday=0) and supplied holiday dates. Weekend/holiday intersection is
  counted once, in weekend.
- calendar.business_offset: signed count excluding start; zero returns input
  date and workday status. No automatic statutory-holiday inference.
- calendar.recurrence_preview: bounded daily, weekly and anchored monthly date
  sequences. Missing monthly day is skipped, not clamped. Output cap and
  truncation are explicit.
- calendar.free_windows: half-open integer-minute intervals within one supplied
  day. Merges overlapping/touching busy intervals, clips to bounds and lists
  gaps. No calendars or personal data are accessed.
- project.critical_path: fixed precedence-only DAG scheduling with integer
  durations, unlimited resources, no resource optimization; earliest/latest,
  total float and a deterministic critical-path witness. Rejects cycles,
  duplicate IDs, unknown/self dependencies, and invalid durations.

Strict date range 1970–2100, bounded lists, fixed keys, no unknown route.
Run:

    python -I -B portable_planning/native_planning.py list
    python -I -B portable_planning/verify_planning.py
    python -I -B portable_planning/verify_planning.py --unified
    python -I -B portable_planning/verify_planning_transport.py

The integration task creates an actual two-sheet workbook and editable SVG
schedule through existing fixed tools; it independently parses both and
compares exact values. No appointments are booked or calendar events made.
