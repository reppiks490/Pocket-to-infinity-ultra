# L03-V4-D · Exact partial-point → known-only declared window handoff

Portable fixed two-family source composition of actual L03-C conditional
residual point feasibility and L09-C window-qualified declared-envelope
ledger. The two distinct quantities stay separate: a count of mathematically
feasible **additional distinct grid points**, and declared interval
arithmetic labeled only by genuinely caller-supplied unique on-grid
timestamps in the known-only roster. Never generate a timestamp from a
range, make hypothetical points a mask, convert residual point counts
into duration or infer measured load/capacity, actual event timing,
operational allocation, evidence completeness, source truth or recovery.
No L19 or held dependency. No suggested assignment.

## Practical workflow and counterexample

A four-second grid step2, held timestamp ID0=0 with declared range
[0,1); ID1 explicitly null unresolved. Scenario A declares ID1 range
[0,1), residual maximum0 because point0 already occupied. Scenario B
declares ID1 range[2,3), residual maximum1. Known-only roster, actual
L03-B request and receipt, and all known-only L09-B/C window/envelope
receipts are exactly identical in both cases. The same supplied unique
point mask labels only its own clipped grid bucket under L09's declared
coordinate contract; the second scenario's hypothetical point2 NEVER
adds any label. The conditional ceiling changes1→2 while the full
known-only window ledger is byte-identical. See exact complete
example.residual_blocked.json and example.residual_possible.json.
All-unresolved example has positive conditional ceiling2 and **no**
known-only unique mask; window ledger still reports missing/nonmask
declared durations and unknown separately. No inferred observation.

Exact input {partial_request,partial_stdout_sha256,
window_ledger_request,window_stdout_sha256}. First actual unmodified
L03-C full partial request, complete declared roster and explicit
timestamp:null; second pin exact raw CLI stdout including LF. Third
actual unmodified L09-C full window ledger request with all original
nested pins; fourth raw actual stdout SHA including LF. Require exact
canonical equality of L03-C's known_reconciliation_request and
known_reconciliation_stdout_sha256 to L09-C's nested qualified_request
.reconciliation_request and reconciliation_stdout_sha256. This is a
binding, not a substitution of L03-C into L09-C. Check literal known
ID/range/timestamp projection in full-declaration order, exact same
grid metadata and H's complete projected timestamps. L03-C validates
non-null supplied range membership, unknown explicitly null, valid
off-grid/out-window held fixed. Never synthesize missing point or
downgrade invalid record. Either actual producer invalid/stale or
valid but different known subset fails closed; no fake joined receipt.

Eleven unique exact reviewed runtime source length/SHA checks preflight
before activation. Same held bytes privately staged, actual literal
L03-C, L09-C and known-only verified A CLIs (A supplies exact known-only
mathematical class, not full partial model). Nested exact B/M/H/A/root
gates preserved, SHA pins actual canonical CLI stdout exactly
as prior tools require. Trusted interpreter/stdlib/OS, not hostile
sandbox. No caller-selected path, arbitrary dispatch or install/network.

Independently reconstruct known-point UTC grid count, unique/duplicate/
missing labels and exact known-only A forced/optional status, off-grid/
out-window counts, clipped elementary declared demand/capacity cells.
Verify all actual window and complement spans and cross partitions
by four classes × four declared status groups, exact duration and
declared demand unit-time counts, known/unknown unique-side denominators
and global duration conservation. Unknown never zero-filled; known
zero capacity remains a declared known bound. No dense-second expansion
production or conditional duration allocation. L09-C itself validates
original runs and fragments; return that full actual nested ledger
and separate full actual L03-C anonymous point-feasibility report so
a consumer can use their existing fields. Each exact source receipt and
scope flag remains visible. No source IDs/timestamps/claims echoed;
window offsets and declared aggregate outputs as in original C.
Explicit flag known_mask_is_partial_roster if unresolved >0,
hypothetical_points_used_as_mask=false,
conditional_point_ceiling_converted_to_duration=false.

Bounds original ≤64 roster/points, ≤8 windows, ≤128 demand rows,
≤64 capacity spans, ≤512 cells; L03-C≤1048576 canonical bytes,
L09-C≤1053696, own raw/canonical/output≤2103296 incl LF; fixed local
120s per literal producer, nested original timeouts unchanged. Strict
duplicate/malformed UTF8/float/-0 numeric metadata rejects, stale
pin, differing known projection/input/source refuses sanitized exit2
no stdout. Valid all-unresolved, empty, unknown known-capacity and zero
result keep existing explicit statuses. No registry/native/host/main
integration/merge/deploy.

Nine actual new methods, 3 exact fixtures, independent small exhaustive
matching and dense-second declared label oracle in tests only; duplicate/
missing/unknown and partial final bucket, fixed off-grid, all-known,
all-unresolved, empty, mismatched valid known-only projection, exact
large sparse64-bucket domain 2,023,833,600 seconds, malformed/stale and
benign dependency marker. No prior product methods recredited.

## Joined source-only use

From clean extraction:
    P=portable_lattice/l03/partial-known-window-handoff
    sha256sum -c "$P/SHA256SUMS"
    python3 -B "$P/test_handoff.py"
    for n in residual_blocked residual_possible all_unresolved; do
      python3 -I -B "$P/handoff.py" < "$P/example.$n.json" | cmp - "$P/example.$n.expected.json"
    done

Minimum complete runtime closure is SOURCE_PINS.json's eleven exact
paths plus the new handoff.py (tests/fixtures/docs included only for
verification and use). All source files separate from any prior
package; no original files modified. Shared L03-B/A/root bytes matched
in both original exact archives. Origin L03-C #109
6e7f2c69fe6178a434c579967f2ed96f6e02ef11 (archive SHA
376a28cbf1eb70b5396907f5ae7430b218dd57f9e9ed5d7e92b0687a87f5e3cc),
L09-C #125 a52a3b14f39bb776fcab312b4e83cd126ca3fc65 (archive SHA
341ba865d4c58843326ec97541abacf4f92959800a85f66cf58bdf09a7bdcd34).
Exact observed main0359cc67963d70792794bb57d6944eaaf76f3589 complete tree
has no L03/L09 paths; this is prospective source-only closure, not
adoption or competing integration PR. Original #244 admission priority
unchanged. Original eleven dependencies embedded ZIP only.
