# Pocket Lattice L18 — exact source-claim reconciliation

Offline Python 3.10+ standard library. No network, provider access, registry dispatch, unit conversion, time-order inference or choice of authoritative truth. Use synthetic claims and identifiers only.

```sh
python3 reconcile.py < example.json
python3 -m unittest discover -v
sha256sum -c SHA256SUMS
```

API: `audit(spec: dict) -> dict` in `portable_lattice.l18.reconcile`. Input exact object `{"claims":[...],"tolerance":"0.01"}`. Every claim has `measurement_id`, `window_start`, `window_end`, `unit`, `source_id`, `revision_id`, `value`. Labels are exact nonblank case-sensitive strings. Window bounds must be real Gregorian UTC seconds in `YYYY-MM-DDTHH:MM:SSZ`, start strictly before end. Treat interval as half-open; no timezone conversion, rounding, overlap merge or temporal revision order. Values/tolerance must be exact plain decimal strings: optional sign, 1–32 integer digits, optional decimal point followed by 1–32 fractional digits. Nonnegative tolerance only. Binary floats, scientific notation, nonfinite and numeric JSON values refused. Decimal comparison uses enough fixed precision for all supported subtraction/carry. Receipt uses unambiguous plain decimal strings with trailing fractional zeros removed; numerically equal forms are equivalent.

Compatibility key is the exact measurement/window/unit tuple. Different contexts remain separate groups and never numerically compared. A group is comparable across sources only if at least two distinct sources have claims. Report min/max/total spread across all claim variants and largest absolute difference specifically between claims of two distinct sources; `tolerance_disagreement` is true only when this latter spread strictly exceeds tolerance. Groups with one source have null cross-source spread/disagreement; total spread can still convey within-source differences. Keep same-source revisions visible as `ambiguous_sources` when multiple distinct revision/value claims exist, even if values agree. No revision ID is inferred to be latest.

Revision identity is (measurement ID, source ID, revision ID). Equivalent context/value repetitions are counted but deduplicated for numerical summaries. Multiple distinct context/value payloads under one revision identity are reported as conflicts, and every affected group is flagged. Numerical results in conflicted groups are diagnostics across supplied claim variants, not accepted truth or resolution. Source lists preserve each distinct numeric claim, not original decimal spelling. No claim is automatically picked, dropped, or reconciled to a consensus.

Bounds: 2,000 claim rows, 128 UTF-8 bytes per label, 2 MiB CLI input; strict UTF-8 and JSON with duplicate property and numeric JSON refusal. API errors ValueError; CLI deterministic JSON error/exit 2, exit 0 for a completed diagnostic report. Input order does not affect output.

Synthetic fixture exhibits exact decimal comparison, repeated revision, source ambiguity, conflicting revision and distinct unit context. ZIP includes source, tests, fixture, expected CLI output and SHA-256 checksums. Rerun commands after clean extraction.

