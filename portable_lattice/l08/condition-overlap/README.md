# L08-V3-F · Condition overlap versus projected tuple overlap

D projects one explicit prospective mapping under one optional set of
source intervals; E compares two different prospective mappings under
the same source conditions. Here two distinct caller-supplied condition
arrays apply to the exact **same** original C common vector space and
same prospective mapping. Separate condition feasibility or even equal
projected target supports does not establish shared hypothetical latent
vectors. This local exact diagnostic distinguishes those facts without
outputting or choosing a latent vector, inferring actual source mass or
any inverse mapping, recommendation or real allocation.

From fresh source ZIP extraction root (Python standard library):

    P=portable_lattice/l08/condition-overlap
    sha256sum -c "$P/SHA256SUMS"
    python3 -I -B "$P/condition_overlap.py" < "$P/example.json"
    python3 -I -B "$P/condition_overlap.py" < "$P/example.overlap.json"
    python3 -I -B "$P/condition_overlap.py" < "$P/example.first-empty.json"
    python3 -I -B "$P/condition_overlap.py" < "$P/example.globally-infeasible.json"
    python3 -B "$P/test_overlap.py"

Input exactly {first,second}, each {request,receipt_sha256}; request
exact D input (common,common_sha256,projection_mapping,
projection_receipt_sha256,conditions). receipt_sha256 is SHA-256 of
the actual D full canonical report excluding final newline. The paired
common objects and SHA, projection mapping objects and original root
audit SHA must be canonically identical; this is intentionally narrower
than inferred semantic equivalence, including array order. Conditions
arrays must be canonically distinct (can still be semantically
equivalent). Each has 0–2 explicit typed source intervals, known
unique categories, inclusive nonnegative integer lower/upper bounds.
Conditions outside original source bounds valid, may leave no vectors.
Original maps, source bounds, fixed target totals and prospective map
are unchanged. Canonical JSON ASCII-escaped UTF-8 with sorted keys and
compact separators, finite values, no Unicode normalization. Typed
vocabularies preserve boolean/integer/real/string; negative real zero
categories refused under narrower D contract, integer tags decimal text.

Four literal exact reviewed dependency source bytes (D/C/B/root)
checked length/SHA before activating exact checked D bytes. Nested D/C/B
independently repeat fixed source checks before compilation. No caller
source paths, import/cache lookup or arbitrary dispatch. Source integrity
pinning is not a sandbox. Actual D.audit invoked independently twice
and full receipt hashes checked. New independent direct typed preimage
sum enumeration over original bounds keeps only vectors satisfying
both original target totals. Determine each vector's membership in the
first and second caller conditions and aggregate by prospective target
tuple and the four disjoint strata neither, first_only, second_only,
both. Explicit two conditions can overlap, coincide semantically or
be disjoint; no assumed independence. Verify both complete actual D
unconditioned and independently conditioned target tuple distributions
and feasible counts, exact common/condition/map digests. No latent
vector or source-coordinate values echoed; repeated producer calls
are dependencies not new method credit.

Output: exact count per stratum; first/second vector counts, union and
intersection of conditioned sets. Sparse target_tuple_overlap rows
contain each attainable common-space target mass tuple and counts
across all four strata. first/second_projected_tuple_count are sizes
of respective conditioned projected supports; projected_tuple_overlap_count
counts tuples attainable separately under both hypotheses.
shared_latent_projected_tuple_count counts tuples with at least one
vector meeting both conditions simultaneously; projected_overlap_without_
shared_vector_count is the exact difference. The latter is not a
number of source vectors. All counts retain source vector multiplicity;
no probabilities, population measurements, inferred actual distributions
or target-to-source linkage. Empty global set, both/first/second conditions
empty, nonempty disjoint and overlap classifications are distinct.
Target aggregate values and hashes can reveal information; synthetic/
public-safe inputs only.

Inherited caps: six source and six target categories per complete map,
256 candidate integer vectors total, two conditions per request, explicit
mass integers 0..2^63−1, exact Python integer arithmetic above 2^53, 524288
combined wire bytes, 262144 output bytes. Invalid/malformed/stale or
incompatible D requests, duplicate/unknown conditions, input/source
tampering or cap exceedance refuse entire result (exit2 sanitized stderr,
empty stdout). Valid impossibility exit0, no actual allocation.

Counterexample: four binary sources a,b,c,d; original row/column
partitions with totals (1,1) each produce two common hypothetical
vectors. Same prospective map collapses all to total2. First hypothesis
a=1, second a=0; each D receipt has exactly one vector and identical
sole target tuple (2), yet intersection=0 and projected tuple overlap=1,
without shared vector. Condition overlap fixture first unrestricted and
second a=1 gives shared intersection1; empty first and globally infeasible
fixtures separately. Tests use independent original typed vector set
intersections and direct target preimage sums, 16 seeded controls;
different valid evidence refusals, semantically equivalent condition
arrays, exact 256 vector cap, high mass, typed categories, stale/malformed
wire and dependency tamper. No gateway/registry/native/host, mutation,
merge/deployment or route activation; exact pinned originals embedded
ZIP only, no loose original changes.

Claim #1 8257495086, #122 parent c54429bf18b2bf41d6503cc8fd58c4e0b093ba35,
observed main 4621cbe6a8ea23f735aaae3d8e8162be40285c66.
