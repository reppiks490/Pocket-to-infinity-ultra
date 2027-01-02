# Pocket Lattice L12 — panel-wave attrition report

Independent Python 3.10+ standard-library tool for synthetic longitudinal panels. No network, dependencies, registry dispatch, live data or inference of permanent dropout. Use only synthetic identifiers; the report contains the supplied identifiers.

```sh
python3 attrition.py < example.json
python3 -m unittest discover -v
sha256sum -c SHA256SUMS
```

API: `audit(spec: dict) -> dict` in `portable_lattice.l12.attrition`. Exact top-level keys `waves` (nonempty ordered list of distinct, nonblank string labels, explicit order preserved) and `records` (list of exact objects `{"id":"synthetic-a","wave":"W1","eligible":true,"observed":true}`). IDs are nonblank exact case-sensitive strings. Eligibility and observation must be actual booleans. Duplicate ID-wave observations fail even if identical. Observation while ineligible fails. Unknown wave labels fail.

The universe is the union of IDs reported at any declared wave; a person never reported anywhere is outside this audit. For each ID and wave, classify exactly one of eligible observed, eligible missing, explicitly ineligible, or unknown/not reported. No imputation of eligibility or observation from other waves. Unknown and ineligible are excluded from the observed fraction denominator. Fractions are represented by exact integer numerator and denominator; 0/0 is explicitly undefined, not a zero rate. The four states sum to universe size per wave. Adjacent 4x4 matrices preserve both prior-wave and next-wave marginal counts including unknown.

Baseline enrollment is first-wave observation. A first observation after the first wave is a later entrant. A returned observer has been observed before but had at least one intervening wave without reported observation; their last observed wave and all gap states are included. Unknown, ineligible and explicitly missing gaps remain distinct. An observation exit means an adjacent transition from observed to any non-observed state, with the destination state retained; it does not imply permanent dropout, departure, or cause. Entrant, return, and exit labels refer only to supplied observations. Consecutive observed waves are not new entries or returns. No statistical claim is made about persons outside the input.

Bounds: 64 waves, 1,000 distinct IDs, 16,000 explicit records, up to 128 UTF-8 bytes per ID/wave label, CLI input up to 2 MiB. Top-level and record key sets are exact, strict UTF-8 and JSON, duplicate JSON fields/numbers refused (the schema contains no numeric inputs). Invalid API input raises ValueError, CLI emits deterministic JSON error and exit 2. Completed reports exit 0. ID/record ordering does not affect the result; wave order is meaningful.

The synthetic fixture demonstrates all four states, delayed entry, returns, observation exit and unknown-not-reported. Package includes source, tests, fixture, exact expected CLI report, verification receipt and SHA-256 checksums. Rerun commands from a clean extraction.

