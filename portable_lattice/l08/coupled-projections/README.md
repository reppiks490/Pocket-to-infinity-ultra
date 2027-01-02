# L08-V3-E · Joint prospective target-map compatibility

The earlier D tool projects one prospective mapping over a finite common
latent source set. Separate D reports do not show whether their target
tuples are simultaneously attainable under the same source vector. This
companion checks two explicit prospective mappings together, keeping the
original C evidence and optional source conditions identical. It reports
an exact sparse joint target-tuple support, not the Cartesian product of
two independent possible sets, and never chooses or estimates a source
vector, performs an inverse map, or recommends a real allocation.

From a fresh source ZIP extraction root (Python standard library):

    P=portable_lattice/l08/coupled-projections
    sha256sum -c "$P/SHA256SUMS"
    python3 -I -B "$P/coupled_projections.py" < "$P/example.json"
    python3 -I -B "$P/coupled_projections.py" < "$P/example.conditioned.json"
    python3 -I -B "$P/coupled_projections.py" < "$P/example.condition-infeasible.json"
    python3 -I -B "$P/coupled_projections.py" < "$P/example.globally-infeasible.json"
    python3 -B "$P/test_coupled.py"

Request exactly {first,second}; each contains {request,receipt_sha256}.
Each request is exact D input (common,common_sha256,projection_mapping,
projection_receipt_sha256,conditions); receipt_sha256 binds the complete
actual D report, canonical JSON excluding the final newline. Canonical
JSON is ASCII-escaped UTF-8, sorted object keys, compact separators,
finite data without Unicode normalization. Both supplied common objects,
common_sha256 and conditions arrays must be canonically identical;
this is stricter than inferred semantic equivalence, including array
order. Two otherwise valid receipts from different C evidence or source
conditions refuse together. Prospective selected versions must differ
from each other and the two original versions. Each must use the same
explicit typed source vocabulary, complete one-edge-per-source selected
mapping and full target coverage; each may use a separate target domain
and target order, no cross-target alignment inferred. Boolean, integer,
real and string remain distinct; negative real zero category refused
under D's narrower contract. Target integer category tags decimal text.

Four literal exact source files (D,C,B,root) checked by length and SHA
before activating exact checked D bytes; D/C/B independently repeat their
fixed nested checks before compile. No caller import/path, unknown code
activation or cached bytecode. This integrity check is not a sandbox.
Actual D.audit runs separately for each supplied request and binds its
exact receipt, C/B/root evidence. New independent direct typed preimage
sum enumeration over original finite source bounds checks both original
target totals, then projects each common hypothetical vector through
both prospective maps and filters the common conditions. Both actual D
reports must match independent exact tuple marginals and feasible
counts, not mere bounds or aggregate counts. Original source evidence
unchanged; every projection conserves mass and each pair count belongs
to the same latent vector. Repeated D calls and upstream producers are
dependencies, not new method credit.

Separate unconditioned and conditioned reports contain first/second
target-tuple marginals, exact joint sparse pair tuple counts, common
hypothetical vector count, distinct tuple counts per map, potential
Cartesian tuple-pair count (first distinct count × second distinct count),
exact jointly attainable pair count and unattainable difference. Do not
enumerate all nonexistent pairs. cartesian_product_fully_attainable is
true only when every Cartesian tuple pair occurs in the finite support;
null when no feasible vectors, not vacuous truth. Zero-vector global vs
conditional infeasibility separate and no available projection claim.
Source vector multiplicities not probabilities, evidence of actual mass,
statistical independence or estimated source distribution. Output only
target tuples, counts and receipt/mapping/condition digests; no source
latent vector, source-level count estimates or selected allocation.

Limits inherited/tightened: 6 typed sources and 6 targets per complete map,
256 candidate integer vectors total, 0–2 exact source conditions, each
declared mass integer 0..2^63−1, exact Python arithmetic even above 2^53,
524288 raw wire bytes total, 262144 output bytes. No partial report on
malformed, stale, mismatched, duplicate, ambiguous or over-cap input:
exit2 sanitized stderr, empty stdout. Valid mathematical impossibility
exit0. No externally inferred values or alignment.

Synthetic falsifier: four binary source categories a,b,c,d; two original
row/column maps each totals (1,1), yielding exactly two shared vectors.
First prospective diagonal r/s projects (0,2) or (2,0); second explicit
u/t map uses the opposite diagonal with different target names, yielding
two tuples as well. Four potential Cartesian combinations but only two
jointly attainable: opposing extremes. Condition a=1 yields one exact
joint pair; a=1 and b=1 yields none under same global evidence; separate
global-infeasible case. Test oracle uses independently typed categories
and direct preimage sums; 16 seeded cases, collision multiplicities,
typed category distinctions, exact 256 candidate cap, large integer mass,
incompatible valid receipts, duplicate prospective version, stale/invalid
receipt and input/wire/dependency guards. Synthetic/public-safe inputs only:
target totals and digests can expose information. No real data, registry,
native/host activation, mutation, merge or deployment. Literal dependencies
embedded ZIP only, no loose changes.

Claim #1 8256729725, #122 parent 25f4ffa379008603fa4b3599b7735b1f73a11a5d,
observed main a353303aa621969524b840c0998b0d26e821f20d.
