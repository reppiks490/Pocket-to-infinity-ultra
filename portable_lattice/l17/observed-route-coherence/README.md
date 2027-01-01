# L17 V4-D — exact observed-chain / declared-route coherence

One narrow fixed source-only composition of actual L07-K observed typed
chain continuity and actual L17-C nominated route revalidation. C
assesses the full declared relationship contracts, dataset content
bindings, and status changes but not reached row identities. K checks
actual supplied child lookups and explicit caller-declared typed child,
bridge and terminal identity declarations, but no route graph.
A passing whole-table contract does not establish stable reached
identities, and failure of an unreachable bridge row can fail a
whole-table FK check without affecting any reached child. No inferred
actual lineage, physical persistence, real-world operation, source
truth, causation, scheduling, execution, selection or automatic repair.

Input exact {chain_request,chain_stdout_sha256,route_request,
route_stdout_sha256,binding}. chain_request unchanged K exact before/
after supplied rows and ordered lookup/identity fields. route_request
unchanged C dual B receipt request. Both caller exact compact sorted
ASCII stdout SHA256 INCLUDING LF. binding exact caller names
{child_dataset_id,bridge_dataset_id,terminal_dataset_id,
terminal_bridge_step_id,bridge_child_step_id}. Exactly three distinct
declared dataset IDs and two distinct named single-input/output steps,
one explicitly nominated two-transition **parent→bridge→child** route,
reverse of the actual child→bridge→terminal lookup direction. This is
a declared relationship orientation, not execution order or lineage.
Both snapshots exact same route by literal named topology and both
explicit ordered G checks. No route mapping inferred from K metrics.

For each side require actual G row-array digest domain
utf8_sorted_json_rows_v1 and precisely three bound dataset row arrays,
with actual declared SHA256 equal to canonical UTF8 sorted JSON array
bytes. Each must match the literal corresponding K supplied whole
child/bridge/parent array, order and scalar types preserved (Boolean
vs integer vs binary64 and signed zero). Two G ordered relationship
contracts exactly match K ordered lookup fields: parent→bridge uses
parent_keys/bridge_parent_keys; bridge→child uses bridge_keys/
child_keys. No subset, fictional input row, normalization, reordering
or field substitution. Wrong array/order/contract or unbound data
refuses even when caller has genuine alternate C receipt.

Eight exact reviewed original runtime sources preflight literal byte
length/SHA before private staging of same checked bytes. Two primary
actual fixed K and C CLI calls, C itself actually verifies B/G chain;
also repeat the two explicitly nominated actual G receipts from C's
nested requests, exact canonical compact ASCII SHA excluding LF,
to compare every actual all-table FK count, rather than just C
projected classes. Fixed paths only -I -B, reduced environment and
bounded timeouts, no caller path, arbitrary dispatch, unknown
activation or install. Trusted interpreter, stdlib, OS and workspace
parents, not hostile sandbox. Original A/FK, B/G/DAG pins unchanged.

Independently recompute complete all-row FK parent uniqueness and
child status using exact typed scalar wire tuples, every declared row
including unreachable, and each actually reached child chain via
unique matching. Check all actual G transition counts, details,
classes, digest binding and declared single path; reconstruct full
actual C per-route report including both-bound row-byte differences,
ordered contract counts, status/detail matrix and receipt-label change.
Check actual K typed-child roster/shared/added/removed counts, all
side status and identity availability histograms, exact A input
digest, full shared joint histogram. Unavailable bridge/terminal
identity (absent/null/duplicate/unreached) does not become equal or
changed. Reached unique terminal count separate from whole-table
status. Count distinct reached bridge rows and FK-invalid **unreached**
bridge rows separately; no inference that a whole-table failure caused
reached-chain behavior. Empty children are unreviewed in G and
not a passing path or shared-child status. Output aggregate counts,
before/after classes, full anonymous K joint histogram and same
supplied source receipt digests; no raw row, identity, route sequence,
key names or content hashes. Changed reached identity counts restricted
to same explicit typed child identity, both reached terminal valid;
availability of user-declared identity is distinct from lookup validity.
No actual identity, persisted entity or external authenticity inference.

Falsifier known shared child switches its supplied bridge lookup to a
different uniquely reached bridge and a typed terminal False→integer0;
both whole-table FK checks still pass on both sides while reached
bridge and terminal identity changed. Second, an unreachable bridge
row's target becomes orphan; full parent→bridge FK fails despite
unchanged valid reached child terminal. Empty child yields unreviewed;
duplicate bridge blocks; terminal identity ambiguity unavailable even
when actual FK passes; signed-real-zero identity distinguished.
Six seeded direct tiny controls, actual 128 rows across each graph
(126 children+one bridge+one parent), exact alternate re-bound wrong
array/order/contract refuses, bad receipt/shape/duplicate, eight valid
input benign source marker gates. Eight new distinct test methods, four
fixed exact CLI fixtures, test-first missing entrypoint red. No repeated
upstream test/producer-call credit.

Bounds inherited K raw≤1MiB and G≤512KiB/128 full rows, C≤2MiB+2048;
outer≤3MiB+8192 raw/canonical, producer stdout≤1MiB+1, G output≤256KiB,
outer≤256KiB output. Numeric lexical original integer<=17, finite
binary64, strict UTF8/duplicate keys; invalid receipt/contract/pin
exit2 sanitized stderr/no partial stdout. Fixed 180s for K/C outer
invocations and 90s per G, original nested deadlines retained.
Synthetic only, no real data, actual source access, credentials,
providers, live brokerage, spend, registry/native execution, merge/
deployment/adoption or held sources.

Exact original K #123 9626835820fa6f53dec94f1ea616aa7b3359bf2e and C
#146 a98dfe9369ef539aa15e8527635862999deb362a, eight unique original
source files including shared FK identical deduplicated. Direct
immutable loose Git blobs independently matched reviewed original
bytes; SOURCE_PINS metadata lists all. Local preregistered/root
design-approved scope, no public claim/source yet. Main
9de0e4dd40e929c3446cd129109fa3902ce8a119 (unrelated Pepe-only advance),
lead #244 8f97c7a2edd13225d9e2540f5753607c1a3235e7.

Replay from extracted source root:
    P=portable_lattice/l17/observed-route-coherence
    sha256sum -c "$P/SHA256SUMS"
    python -B "$P/test_coherence.py"
    for n in pass-changed unreachable-orphan empty-child blocked; do
      python -I -B "$P/coherence.py" < "$P/$n.json" | cmp - "$P/$n.expected.json"
    done
