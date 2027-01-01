# L08 V4 C — paired typed mass cancellation under two declared versions

Fixed synthetic ordinary-data diagnostic for two explicit hypothetical
proposals in the **same** validated grouped interval domain. The prior
B checks one complete proposal's domain membership. This module asks
what equal-total change between two caller-supplied proposals remains
visible under each declared projection, and what cancels inside target
categories. This is a reporting-resolution diagnostic, not a choice,
inverse mapping, actual mass, inferred source distribution, actual
allocation, recommendation, automatic relaxation or registry operation.

Exact input {grouped_request,grouped_receipt_sha256,left,right}, each
left/right {proposal,membership_receipt_sha256}. Same literal A request
and receipt binding for both. Actual B independently recomputed for
each exact whole proposal, canonical sorted compact ASCII receipt
SHA256 without LF, same A/G/C/reverse/root validated domain. Verify
both complete B receipts and shared domain counts/classification.
No changed mapping, intervals, constraints or proposal selection.
Proposal shape and original typed grammar exact B, all declared source
coordinates incl zero present once; bool/int/real/string literal types
distinct, same typed real equality, negative real zero refusal, no
gateway lexical workaround. Actual B preserves invalid/nonmember
distinction; independently reconstruct literal typed preimages and
all B discrepancy counts/member flags; no inferred identities.

Both proposals must be independently grouped members AND have
equal total mass before emitting a movement comparison. Outside
domain yields withheld_nonmember, equal-domain unequal total yields
withheld_unequal_total; movement null, membership/equal total Booleans
retained, no adjustment or suggestions. Within-domain identical
proposal gives compared zero, not withheld. No raw proposal, category
labels, individual coordinate counts/deltas, selected allocation,
target sums, raw group sums or amount-per-target output. Aggregate
mass/discrepancy information and digests may expose sensitive
low-entropy details; synthetic/non-sensitive explicitly supplied only.

For exact equal total, source signed deltas right minus left conserve:
sum positive=absolute sum negative=source moved mass; absolute source
delta=2*moved mass. Under each explicit mapping, independently sum
each target's signed preimage changes and verify exact identity to
difference of independently projected complete proposal totals.
Projected positive and negative mass match, no greater than source
movement. Within-target cancellation is exact sum across targets
of min(positive-source movement into that target, magnitude of
negative-source movement within that target). Verify projected moved
mass plus cancelled mass equals source moved mass for each version
separately. Output anonymous exact source/target changed/unchanged
counts, aggregate increase/decrease/absolute/moved mass, within-target
cancellation, whether version target totals unchanged; group sums
changed/unchanged aggregate count only. Groups may overlap, no sum
conservation or count-based independence across groups claimed.
No target category alignment across versions, no real-world movement
or redistribution inferred; this is algebra of supplied proposals.

Practical falsifier: before maps a,b→x,c→y; after a,c→x,b→y.
Explicit same-total admissible unit proposal a→b has aggregate moved
mass1, before target movement0/cancellation1, after movement1/cancellation0.
Explicit a→c reverses the projection visibility. Same source movement
does not imply same reporting movement. Both are independently B
grouped-admissible with explicit all-target group total1; neither
chosen/suggested. Nine distinct new test methods, eight independent
seeded tiny direct preimage checks; actual typed False/0/0.0/"0"
256-candidate domain; exact mass above2^53; identical, nonmember,
unequal total, explicit overlapping-group changed counts, stale/shape/
pin refusals and six benign marker refusal controls. 3 fixed CLI
fixtures (before-cancel, after-cancel, withheld), no previous method
credit. Initial red missing entrypoint then new tests green.

Bounds: inherited B/A/G/C root 6 categories each side,256 bounded
candidates,4 group constraints, nonnegative integer source counts
0..2^63-1, exact integer aggregate arithmetic. Wrapper raw/canonical
<=524288+8192, inherited B<=524288+4096 each, output<=262144 incl LF.
Literal source scalar grammar and 620-character numeric token cap,
strict UTF8/duplicate keys/nonfinite refusal, malformed or mismatched
source/pin exit2 sanitized stderr/no stdout. Six exact reviewed
source lengths/SHA preflight before same held B buffer compile,
nested exact reviewed sources unchanged. Trusted interpreter/OS/
stdlib, not hostile sandbox. No arbitrary source dispatch, network,
provider, install, route/gateway fix, merge/deploy.

Exact #122 parent63ae8228c373fe9661d058d3afa8c9736df6cd94, observed main
d3383982a664684168e8a854f553d3958859be22. Exact prior B immutable readback
ZIP SHA 4f1c6184d56d97536c0321007e097f5e9913cfcb660c8d869ca2cfbb28d41d75.
Six unchanged runtime sources embedded only, no lead/held/native/main
changes. Local work before root approval.

Replay:
    P=portable_lattice/l08/paired-mass-cancellation
    sha256sum -c "$P/SHA256SUMS"
    python -B "$P/test_cancellation.py"
    for x in before-cancel after-cancel withheld; do
      python -I -B "$P/cancellation.py" < "$P/$x.json" | cmp - "$P/$x.expected.json"
    done
