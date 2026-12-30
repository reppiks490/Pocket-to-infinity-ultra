# Astral T-216 selected calendar recovery

Six owner-authored operations extracted from the exact pinned Astral source; no other runtime or loader copied. Input shape tightened to bounded data, explicit options. Dates are Gregorian, Excel 1900 fictitious serial 60 is null, ISO durations exclude months/years. Rotation labels are caller-provided project labels; no person records, network, system clock or providers.

Run:
- `python -B verify.py /tmp/calendar-cases.json`
- `node verify.mjs /tmp/calendar-cases.json`
- `python -B cli.py calendar.duration --args '{"duration":"P2DT3H"}'`

649 independent controls (627 positives, 22 refusals) each native Python and JS; identical selected operations tested in prepared site source using actual Worker and generated browser, all previous 1101 descriptors and 808 examples preserved. Clean archive 1107 total, 814 local examples passed, 327 checksums, no network. Site publication not yet authorized. Owner-reported full Home 02 scope remains separate. See RECONCILIATION.json for exact comparison and limits.
