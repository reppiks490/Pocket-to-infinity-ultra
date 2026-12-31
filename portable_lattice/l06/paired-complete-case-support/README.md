# L06-V3-G: explicit paired complete-case support

Fixed offline synthetic observed snapshot comparison. Input exact B
stability_request before/after snapshots, caller expected full canonical
B receipt SHA-256; explicit fixed selected optional-column subset;
row_correspondences list of unique partial one-to-one zero-based
before_index/after_index ordinal pairs within identical literal stratum
ID; paired_thresholds exactly one named entry per stratum with
minimum_both_complete integer 0..256 or null to withhold. B actual
same-contract validation, original A and missingness exact receipts;
no inferred identity, matching, cross-stratum join, causal transition,
population inference, actual selection, imputation or source alteration.
Pair ordinals are explicit caller relations, not inferred longitudinal
identity. No raw values or individual ordinal witnesses emitted.

Recompute pinned B exact full receipt, independent direct selected
required+optional field presence/nonnull on every supplied row. Within
each stratum, exact paired four-cell completeness: both, before_only,
after_only, neither. Unpaired before and after denominators and complete/
incomplete counts remain separate. Reconcile both total support and
source denominators to actual B, and exact after−before total support
delta to paired gains−losses plus unpaired complete-count difference.
Paired both-rate exact numerator/denominator; null when zero pairs.
Explicit paired count threshold separate from original B snapshot
minimum. Null threshold => withheld status (null), zero threshold
mathematically passes even zero paired rows, not a nonempty rate.
 
Every relevant field reports exact ordered 3x3 paired state contingency
matrix, rows before, columns after, order absent/null/observed, plus
separate unpaired state vectors on both sides. False, zero and empty
strings observed, not coerced. Matrix marginal+unpaired counts agree
with actual A full supplied column counts on both sides; all counts
conserved. Data rows not rewritten, canonical snapshot digests unchanged.
Exact row correspondence digest canonical sorted ordinals, not the
ordinals or values themselves. No probability or recommendation.

Falsifier identical exact B receipt and total support1 each side:
two explicit pairs identity relation gives both1/neither1; swapped
relation gives both0 and before-only1/after-only1. Partial pairing example
total delta0 yet paired gain-loss -1 and unmatched difference+1. Distinct
from B unpaired snapshot and C/D/E/F hypothetical gain/loss states.

Bounds inherited B ≤8 candidate fields, ≤4 named strata, ≤256 rows
per side, ≤32 fields, ≤256 unique explicit pairs; 512KiB raw/canonical
wrapper,4MiB output. Strict UTF8, duplicate keys, invalid domain or
pair/threshold/mismatch refused exit2 no partial stdout. Literal exact
three source length/SHA pins verify complete closure before same-buffer
B activation, B/A nested exact loaders. Trusted interpreter/entrypoint/
controlled extraction required, not hostile-runtime sandbox. No registry,
native, deploy or external data. Ten methods incl20 seeded independent
direct contingency/count controls, 256-pair cap, aggregate-only privacy
fixture, benign tamper, null/false/zero/empty, threshold and mismatch,
one fixed actual CLI. No repeat upstream method credit.

From verified extraction:
```sh
cd portable_lattice/l06/paired-complete-case-support
python3 -B test_paired.py
python3 -I -B paired_support.py < example.json | cmp - example.expected.json
```
