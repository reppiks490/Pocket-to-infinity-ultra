# L17-V4-C: nominated route revalidation across supplied content snapshots

Two exact pinned L17-V4-B nominated route-family receipts under a
fixed same-declared-topology contract. Actual G relationship path checks
reexecuted on both supplied snapshots. A mathematically passing named
route can retain its pass count even when content-bound row arrays or
the ordered relationship key contract changes; conversely changing a
declared digest label on an unbound dataset does NOT prove any bytes
changed. Distinct from prior declaration-only graph/descendant delta,
G single-snapshot path integrity, A max disjoint support and B
single-snapshot nomination validation. Useful for explicit witnessed
revalidation bookkeeping, no causal attribution, source identity/truth,
actual lineage, automatic invalidation, graph mutation, route choice,
execution, scheduling, dispatch or operational resilience.

Exact request {before,after}, each exact {request,receipt_sha256}.
Unchanged B route-family request; caller SHA256 of canonical compact
ASCII-escaped sorted JSON B report WITHOUT LF. Actually invoke B and
G (from corresponding original relationship_request and digest)
for both snapshots, exact five reviewed literal runtime source
buffers checked length/SHA before either activation, stage same checked
bytes privately, fixed CLI -I -B reduced environment,90s each nested
original limits. Actual B qualifies original bottleneck and G; G checks
root DAG, explicit row array digests, ordered typed FK receipts and
every transition. No arbitrary code, source path, dispatch or registry.
Trusted interpreter/stdlib/OS, not hostile-host sandbox. Exact upstream
source embedded inside ZIP only, no loose dependency edits.

Require same typed declared topology: identical dataset IDs and kind,
same step IDs with identical input/output dataset sets, same explicitly
nominated source/target, same exact ordered caller route sequences.
Permutation of graph inventory or input/output references allowed,
not different routes/topology; out-of-model structural delta refuses.
Independently verify actual G content-bound dataset receipt list equals
supplied row arrays under original UTF8 sorted JSON row-array digest
domain, exact declared row digests, and actual G declared transition
map / relationship receipts; reconstruct each B per-route evidence
class from actual G statuses, require exact route record and class
count parity. Preserve checked-pass, checked-fail, unreviewed and
detail (checked FK pass/failure, empty children unqualified, no explicit
relationship check). No interpreting empty as pass.

For each caller route ordinal, compare unique route dataset digest
labels. If BOTH snapshots explicitly content-bound supplied row arrays
verify canonical exact row bytes equality/inequality against declared
digest change (preserve row order, typed values including signed zero).
Report changes both-content-bound separately from changes where
one/both snapshots unbound; unchanged digest labels NOT source-truth
or external availability. Contract comparison per transition: both
checks same ordered parent and child key arrays, changed ordered key
contract, added/removed check, neither checked. Exact same contract
does not imply same source values; receipt hash change count only for
both explicit FK checks (receipt is result evidence, not raw content).
Full before→after status and detail matrices and route evidence class
transition; no attribution of evidence change to digest/contract
difference without evidence. Per-route counts intentionally overlap
if routes share datasets/steps, never sum as affected unique population.
No row/key values, source IDs, declared content digests, raw route
sequence or chosen route output. Input/producer digest labels remain
reproducibility only, not privacy/authenticity.

Falsifier identical R→A→T topology and both explicit FK passing,
alter A non-key row payload: class all_checked_pass unchanged but
one explicitly both-bound changed dataset digest/content. Alternate
literal key pair contract preserving same counts/claims distinguishes
contract change from content change. Unchecked T digest label change
is only a not-both-bound label diagnostic; added FK check is not an
actual new route. Failed and clean empty-child statuses distinct.
No revalidate/repair actual data from these diagnostics.

Original B/G bounds inherited32 datasets/steps, 128 edges/triples,
16 row arrays/128 total supplied rows/8 checks, 1..8 routes each up to
31 transitions. Outer raw/canonical <=2MiB+2048, each B actual input
<=1MiB, G<=512KiB, output<=262144, strict UTF8 duplicate keys, finite
numerical tokens and original domains, malformed receipt/topology/
route/dependency mismatch fail closed exit2 static stderr/no stdout.
Eight new actual methods including six seeded independent bound-set/
contract controls, row payload, alternate keys, unbound label, missing/
failing/empty checks, reorder vs changed route refusal, all five
changed/missing literal runtime source gates. First targeted missing
entrypoint red, full eight green; four fixed exact CLI fixtures. No
upstream test credit.

From checked extraction:
    P=portable_lattice/l17/nominated-route-revalidation
    sha256sum -c "$P/SHA256SUMS"
    python3 -B "$P/test_revalidation.py"
    for n in example-content example-contract example-unbound example-status; do
      python3 -I -B "$P/revalidation.py" < "$P/$n.json" | cmp - "$P/$n.expected.json"
    done

Local reviewed source only, origin #146 981d8fd055c34e9f4237e19f5c57fc95fd0ee3f9;
main 0359cc67963d70792794bb57d6944eaaf76f3589. No actual deployment/
native activation/registry/merge, no public writes pending review.
