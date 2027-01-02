# Lattice V4 source admission: batch 1

Exact inspected main: `2dae15a92c337413e931c567e0a899127e37b78b`. Candidate-only lead review in #244; no merged/main/native/host/deploy claim.

Index SHA256: `b647527a8ea1b4d2a79171c53027d14962e0f450094833d317bdf557bdfc1f2a` (61226 bytes).

Fresh main target check (receipts originally qualified against `3773e1c2ff2301219792fc6ee3db1a92078167be`): all 80 distinct primary targets absent, exact canonical/Pepe/native matches rechecked against new main, plus optional alternatives. No source re-execution.

81 candidate path occurrences, **80 unique additive primary paths**, 317851 bytes; zero conflicts. L03 root staged once across L03/L09. Existing primary-scope replay counts: 95 methods / 16 fixed CLI fixtures; no new product/test credit. Optional alternatives excluded.

| Lane / origin PR | Primary files | Existing methods / CLI | Narrow scope |
|---|---:|---:|---|
| L03 / #109 | 5 | 16 / 1 | Uncertain point matching |
| L04 / #84 | 12 | 24 / 3 | Bitemporal surface |
| L05 / #111 | 4 | 0 / 1 | Detached verifier only |
| L06 / #124 | 11 | 8 / 2 | Own/common Boolean denominators |
| L07 / #123 | 13 | 19 / 1 | Typed two-hop chain |
| L08 / #122 | 5 | 10 / 1 | Explicit version mass |
| L09 / #125 | 21 | 10 / 5 | Grid/envelope reporting mask |
| L12 / #139 | 10 | 8 / 2 | Common eligible denominator |

Exact primary matches at existing alternate paths (not overwrites):
- `portable_lattice/l03/grid_coverage.py` → `portable_pepe/native_data/grid_coverage.py` (same blob).
- `portable_lattice/l07/foreign_key_audit.py` → `portable_pepe/native_data/foreign_key_audit.py` (same blob).
- `portable_lattice/l08/crosswalk.py` → `portable_pepe/native_data/crosswalk.py` (same blob).
- `portable_lattice/l09/interval_ledger.py` → `portable_pepe/native_data/interval_ledger.py` (same blob).

L05 optional full 14-file actual-C producer/verify closure has 8/2 existing tests/fixtures; L07 optional full 20-file root+chain has 29/2. Both are alternative scopes, not additional primary paths or replay credit. L03 original hash-then-import needs held-buffer qualification before arbitrary runtime activation. L08 known native lexical discrepancy is not repaired by canonical source admission.

Lead next action: review only exact listed additive text/source files at current main, recheck ownership and rerun candidate then relevant joined verification separately. No archive, native/registry rewrite, whole-PR merge, activation or deployment. Exact path/blob checks are scoped to canonical Lattice and native/Pepe trees, not semantic equivalence.
