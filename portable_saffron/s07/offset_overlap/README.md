# Saffron S07 — explicit-offset interval overlap

Convert two supplied half-open intervals to UTC, compute actual elapsed whole seconds and exact UTC overlap; report nominal wall-label subtraction separately. Same wall labels with different offsets are not the same instant, and touching UTC intervals have no overlap. Explicit offsets model the caller's supplied assumptions, NOT geographic IANA zone rules, DST verification, scheduling or live calendar access.

```sh
python3 offset_overlap.py < example.json
python3 -m unittest -v test_offset_overlap.py
```

Example: supplied midnight offsets -05:00 then -06:00 yield elapsed 90,000 seconds although wall labels differ by 86,400. The second interval intersects for 7,200 seconds. Supported format YYYY-MM-DDTHH:MM:SSZ or signed HH:MM offset, whole seconds, maximum absolute offset 14:00. Naive stamps, unknown -00:00, invalid dates, leap seconds, nonpositive elapsed intervals and unsupported offsets refused. Max 32,768 bytes. Exit 2 on invalid input. Only standard Python library. No named zone inference; civil date coverage (S06) is a different quantity.

Python 3.12.16: eight actual CLI subprocess tests passed after initial red missing script; synthetic short/long offset days, repeated wall time, touching, cross-midnight, naive/unknown, invalid offset and reverse boundaries. Not native host/deployment or full project test.
