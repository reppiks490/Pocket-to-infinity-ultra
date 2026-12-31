# L13-V3-B — exact same-evidence contract evolution impact

Fixed offline comparison of two explicit caller-declared scalar contracts
against exactly the same supplied JSONL bytes and actual accepted physical
line inventory. Not a migration, schema inference, rewrite, row pairing,
future validity, source authenticity or automated decision.

Input exact source_base64, source_sha256, accepted_sha256 (original L13-A
contract checker format), old_contract, new_contract (each original A scalar
contract fields and unknown_fields) and receipt_sha256 (exact old/new
full original A receipt digests). Actual pinned A audit invoked separately
on same supplied bytes, full exact receipt digests rederived and checked.
Canonical UTF8 JSON sorted keys, compact separators, finite values, no
terminal LF. Source SHA exact raw bytes; accepted SHA canonical actual
L16 accepted record array including physical line and raw line hash.
Digests bind supplied content, not external source, identity or authenticity.

Independent per-accepted-record declaration predicate reconstruction:
required absent, null disallowed, nonnull explicit scalar mismatch,
unknown field under reject; compare full side reason counts, actual A
row-valid/invalid counts and original capped ordinal witness lists. Same
actual L16 raw bytes classified once more; old/new quarantine counts, reasons,
witnesses and accepted digest must match; exact L01 whole-data profile
digest agrees. L06 declared-column receipts may differ when columns differ,
not a data change. No silent drop of L16 accepted records outside inherited
stricter validator domain; whole request refuses.

Four exact row transitions both_conform, gained_conformity, lost_conformity,
both_invalid sum to all accepted rows, each side margins independently
reconciled. Equal old/new total valid rows may hide opposite row-level
changes (fixture). Even both-invalid rows can change violation reasons.
An occurrence is keyed by accepted row and literal field/reason/observed
kind. Every old violation either persists or resolves; every new violation
either persisted or was introduced. Per-field exact reason contribution
counts conserve old/new totals. Declaration rule display uses sorted allowed
types (set semantics), required/nullable, unknown policy if undeclared;
declaration_added/removed/changed, unknown_policy_changed, or unchanged.
An order-only allowed-type list change isn't a changed rule though exact
contract digest differs. Top-level unknown policy changes displayed even
when no undeclared field occurs. Rule change doesn't itself imply data
migration, or any violation on supplied rows.

Transition witnesses for changed issue-set rows (including invalid-to-invalid
reason changes): first 64 accepted physical ordinals and line hashes, transition
label/valid flags/side counts and introduced/resolved/persisted set digests
(sorted field/reason/kind triples), omitted count exact. Full counts never
truncated. Quarantine separately reports complete reason counts and first 64
ordinal/line hash/reason witnesses, omissions exact; no quarantine row made
valid by contract change. Empty accepted roster validity null as original
A (all-rejected source remains false). No row values or raw payload echo.
Explicit field names and hashes can be sensitive; synthetic only.

Raw/canonical input ≤4MiB inclusive, output canonical JSON ≤4MiB. Inherited
A/L16 limits (2MiB source, 10000 physical lines), 1000 accepted rows, 32
declared fields per contract, 128 combined observed/declared fields per side,
original scalar, finite numeric and UTF8 bounds, 1MiB canonical row budget.
Malformed/stale/overlimit/producer mismatch exit2 stable sanitized stderr
and no stdout. Valid diagnostic evolution receipts exit0, not migration
authorization.

Literal four immutable sources preflight every exact length/SHA before
activation; reviewed A compiled from held exact bytes. A's original fixed
loader independently verifies and compiles its three literal same-byte
dependencies, no unverified reread, cache or caller selection. Recommend
fresh isolated CLI -I -B; not a sandbox for hostile interpreter/stdlib.

Claim #1 8254086930, PR #136 exact parent
1adafec6fd4b51a9a56b478c3f251a12f9d390ff, observed main
9bfa15b5c3aabdf958b511450f5e258c3fde8f4c. SOURCE_PINS.json exact remote
reviewed Git blobs and source SHA. Four untouched dependencies only in
standalone ZIP; no loose dependency overwrite.
17 actual methods, 30 seeded independent full-row oracle comparisons;
two fixed CLI fixtures equal-valid margins opposing transitions and mixed
quarantine/known transitions. Test-first missing CLI red observed.
Tests cover both-invalid reason changes, unknown/declaration changes,
type-order, Unicode, bool/int/real/null/absence, exact same physical ordinal,
stale receipt, raw value non-echo, witness caps, inherited row/field/data caps,
exact raw4MiB/+1 and benign modified source marker not executed. No extra
count for repeated actual A invocations. No native/registry/external writes
or deployment claim.

From fresh extraction:
  sha256sum -c portable_lattice/l13/contract-evolution/SHA256SUMS
  python3 -B portable_lattice/l13/contract-evolution/test_evolution.py
  python3 -I -B portable_lattice/l13/contract-evolution/contract_evolution.py < portable_lattice/l13/contract-evolution/example.json | cmp - portable_lattice/l13/contract-evolution/example.expected.json
  python3 -I -B portable_lattice/l13/contract-evolution/contract_evolution.py < portable_lattice/l13/contract-evolution/example.quarantine.json | cmp - portable_lattice/l13/contract-evolution/example.quarantine.expected.json
