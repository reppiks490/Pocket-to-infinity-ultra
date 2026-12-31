# L07-V3-F — higher-order declared candidate group support

Fixed offline synthetic diagnostic over actual L07-V3-E pairwise candidate
overlaps. E compares two explicitly nominated children at a time; F compares
one explicit group of exactly three or four children. Exact candidate bridge,
terminal and bridge→terminal edge membership masks distinguish pairwise
overlap from genuine all-group intersection. Not actual selected match,
record linkage, causal relation, finding an actual shared terminal, repair,
join, inference, source truth, graph or row mutation, ranking or deployment.

Input exactly {overlap,overlap_sha256,group}. overlap original E request
with exact D/C/B/A/FK receipts and all pair nominations, overlap_sha256 full
actual E canonical ASCII sorted compact JSON SHA without LF. group exactly
3 or 4 unique lowercase 64-hex declared child identity digests, existing
original E verified roster. Require actual E nominations exactly all
unordered pairs of this group (3/6, ≤E cap8), no extra/missing pairs or
same child twice. Canonical group sorted by digest defines bits/axis;
no inferred identities, pair or membership. Actual E recomputed and exact
receipt SHA pinned; E validates D/C candidate identities globally complete
and unique over full snapshots. If any E pair unqualified, withhold whole
group both snapshots and return actual E child reasons (no partial counts).
Otherwise recompute D and C actual full receipt and bind exact hashes;
reconstruct complete typed candidate sets using actual C physical row
ordinals and exact D valid identity gate; verify full D retained+per-side
removed/added digest receipts/counts. Original C/D/E all actual terminal
states remain blocked_upstream, not an actual selected terminal.

Per type and side, independent full typed tuple membership mask
(one bit per nominated child), sparse occupied nonempty masks only,
exact count and one deterministic minimal canonical digest witness per
occupied mask. Omitted nonempty masks zero. Every nonempty inclusive subset
(≤15; exact count of candidates present in all subset members) derived
from masks. Exact multiplicity histogram 1..group size, union total,
individual counts, all-group count, and pairwise-but-not-global flag
(all pair intersections positive yet full group zero). Verify total
unique member and occurrence conservation; each singleton support equals
actual set cardinality. Reproject each E pair count AND full shared/
left-only/right-only digest witnesses directly from exact masks, not
hash-only intersection. Exact full typed equality is authoritative:
bool/int/real/string distinct, signed real zero distinct, literal text
and ordered explicit composite keys; bridge and terminal sets separate.
Report all-group shared count delta before→after. No raw row, ID tuple
or full values. Hashes may disclose sensitive identities, synthetic only.

Falsifier: 3 children each two bridge candidates with unique distinct
terminals, all remain divergent_unique and actual blocked. Before terminals
{T1,T2},{T2,T3},{T1,T3}, all pair intersections count1, triple0. After
{T1,T2},{T1,T3},{T1,T4}, all pair intersections count1, triple1. Same
individual and pair C/E cardinalities cannot determine all-group support;
no claim full E receipt equality. Distinct children same reference can share
candidate edges, still not actual selected match. Separate withheld fixture
with unqualified bridge identity.

Caps inherited C/D/E/A/B/FK: <=256 rows per table, <=4096 bridge and <=8192
terminal candidate incidences across both snapshots; 3/4 group members,
exact complete 3/6 unordered nominations and at most 15 masks/subsets per
type/side. Outer raw/canonical <=1MiB, output <=4MiB, strict malformed/
duplicate UTF8/digest/cap refusal sanitized exit2 no stdout. Valid withheld
group exits0 diagnostics. All six literal exact reviewed source lengths/
SHA preflight before activation of held E bytes; nested E/D/C/B/A fixed
loaders independently verify and compile held original bytes, no arbitrary
input-selected import/code, cache/third-party dispatch, network or install.
Trusted interpreter/stdlib/OS required, not hostile filesystem/concurrent
tamper sandbox. Minimal package: six exact original reviewed runtime source
files plus this own source/tests/fixtures/docs; no unrelated archive modules.

11 new methods, 50 independent seeded 3/4-member exact set-projection oracle
groups (100 snapshots), four-way histogram, typed identity, shared edges,
ordering/pair completeness/withhold/cap/transport, six benign tamper markers
before activation. 2 new actual exact CLI fixtures. Actual E/D/C/B/A/FK
invoked inside tests; no new credit for repeated upstream calls.
Claim #1 8257407826, exact #123 parent 79cbc45c4201d3924b049bacf53bbe9b585892af.

Replay:
```sh
sha256sum -c portable_lattice/l07/group-candidate-support/SHA256SUMS
python -B portable_lattice/l07/group-candidate-support/test_group.py
for x in group withheld; do
 python -I -B portable_lattice/l07/group-candidate-support/group.py < "portable_lattice/l07/group-candidate-support/example.$x.json" | cmp - "portable_lattice/l07/group-candidate-support/example.$x.expected.json"
done
```
