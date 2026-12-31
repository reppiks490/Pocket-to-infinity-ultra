# L02-V3-G · Exact typed aggregate invariance

C/D/E describe original row/presence/type constraints and side compatibility;
F counts subsets of explicit nominations. None determines whether a caller's
specific literal-value occurrence count is invariant under admissible side
alternatives. This companion reports that exact diagnostic, not a selected
merge, repair, recommendation, inferred distribution or real-world action.

From a fresh source ZIP extraction root (Python standard library):
 
    P=portable_lattice/l02/aggregate-invariance
    sha256sum -c "$P/SHA256SUMS"
    python3 -I -B "$P/aggregate_invariance.py" < "$P/example.json"
    python3 -I -B "$P/aggregate_invariance.py" < "$P/example.obstruction.json"
    python3 -I -B "$P/aggregate_invariance.py" < "$P/example.infeasible.json"
    python3 -B "$P/test_invariance.py"

Request: exact F object (base,left,right,key_fields,snapshot_sha256,
receipt_sha256,constraints,feasibility_sha256,cores_sha256,influence_sha256,
nominations), obstruction_sha256 (SHA-256 of canonical actual F report,
excluding final newline), and predicates, an ordered array of 1–2 distinct
objects. Allowed predicates are exactly {field,kind:"literal",value} (value
is a non-null scalar), {field,kind:"missing"} or {field,kind:"null"}. No
expressions or inferred fields. Field names are nonempty UTF-8 strings of
at most 128 bytes; scalar text up to 4096 bytes, integers within exact
portable +/- (2^53-1), finite real numbers. Literal comparison uses canonical
UTF-8 compact JSON with sorted keys, no Unicode normalization, preserving
boolean vs integer vs real vs string and positive vs negative real zero.
Missing differs from present null, and literal predicates do not match
absent values. Duplicate row occurrence counts are retained.

Eight literal exact immutable reviewed dependency files are checked by size
and SHA-256 before activation of the exact checked F bytes. F and nested
fixed E/D/C/B loaders independently repeat their own closure checks; no
caller-selected source path/import, cached bytecode or arbitrary dispatch.
This is integrity pinning, not a hostile OS sandbox. Actual F recomputes all
the original A/C/D/E receipt bindings and nomination subsets; this new audit
recomputes A and uses independent whole-key row-token Counter indexing,
matches every A group status/digest/side count/nonconflict selection, then
enumerates all whole-side combinations directly against original constraints.
All global/all-nomination feasible totals must agree exactly with F. The
original constraints remain unchanged: predicates are observations, not
additional restrictions. No producer proof is promoted into a selected
assignment. Repeated producer calls are not new method credit.

Output identifies original source, full receipt and predicate digests, not
literal or key payloads. Separate global and nominated distributions list
numeric count tuples in supplied predicate ordinal order, with exact
combination multiplicity. Each sums to its exact feasible count; nominated
multiplicities cannot exceed global multiplicities. Per-predicate min/max
and invariant are exact over each nonempty feasible set; joint_invariant
is true iff only one tuple occurs. An empty feasible set gives empty
distribution and null bounds/invariance (unavailable, not vacuous truth).
Classification retains F's globally_infeasible/nominated_obstruction/
nominated_feasible distinction. Combinations not distinct datasets,
probabilities, statistical estimates or evidence of source truth. No row,
predicate literal, key, new choice or merged data echo; aggregate values and
digests can still disclose information, synthetic/public-safe inputs only.

Bounded wire <=524288 bytes, <=300 supplied rows total, <=262144
canonical row bytes, <=4 conflicts (81 combinations), <=4 explicit
nominations, <=8 original constraints, <=2 distinct predicates, output
<=262144 bytes. Strict JSON duplicate key/UTF8/nonfinite validation and
inherited source limits. Stale/missing/extra receipt, invalid predicates,
duplicate/unknown nomination, source tampering and over-cap request refuse
entirely with exit 2, sanitized stderr and no stdout. Valid impossibility
has exit 0; no actual operation implied.

Synthetic counterexample: two typed keys (integer 1 and boolean true),
every side one row per key with string p/q values and same numeric side
field type, differing values. All nine alternatives satisfy row_count=2
and p string occurrence=2, but count of literal p="A" ranges 0..2.
Caller nomination on integer key fixes q="X" count while p count remains
variable. Other fixtures preserve global feasibility but all nominations
impossible, or globally impossible. Tests independently use direct typed
tuple identities, float.hex including signed zero and original rows, not
production JSON token comparison; 16 seeded controls, caps/refusal, missing
vs null, duplicate and type distinctions, benign dependency tamper. Historical
test-only A CLI uses clean fixed source path for its conventional imports;
production source loader uses fixed verified identities. All originals
embedded ZIP only, no loose dependency writes. No registry/native/host,
actual merge, deployment or source completeness claim.

Claim #1 8256484927, #85 parent a05ae4e72b1bc1f86ff92d58f63150be86394b88,
observed main a353303aa621969524b840c0998b0d26e821f20d.
