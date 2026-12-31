# L08-V3-B — conditional reverse mass bounds, no guessed inversion

Fixed offline synthetic mathematical audit for an explicitly supplied valid
selected many-to-one category crosswalk, exact integer target totals and
caller-declared per-source nonnegative integer lower/upper constraints.
Unlike L08-V3-A forward fixed-mass version comparison, it asks which source
masses are mathematically possible conditional on supplied constraints.
No inferred source allocation, guessed inverse, preferred distribution,
selected estimate, truth, provider, registry, native, or external action.

Exact request:
```json
{"mapping":{"source_vocab":["a","b"],"target_vocab":["x"],"selected_version":"v","cardinality":"many_to_one","edges":[{"source":"a","target":"x","version":"v"},{"source":"b","target":"x","version":"v"}]},"target_totals":[{"category":"x","count":5}],"source_bounds":[{"category":"a","lower":0,"upper":4},{"category":"b","lower":2,"upper":4}]}
```
Selected version only, exactly declared source and target vocabularies,
nonempty, typed unique, full mapping coverage and valid pinned L08 audit.
No other versions, missing/duplicate/unknown/conflicting edges, null,
unknown/duplicate or omitted target total/source bound, reversed/negative
bounds, bool or real count tokens. Explicit zero required rather than
inferred. Counts/bounds exact integers 0..2^63-1. Independent selected
groups, caller-declared assumptions only. Original L08 category identity
distinguishes boolean, integer, finite real, string; normalize signed real
zero to one real zero, distinct from integer zero and boolean false.
Integer category output tags use exact decimal string. Category integer
bound 2048 bits, strings max 512 UTF-8 bytes, literal Unicode ordering.
Aggregate exact Python integer sums can exceed IEEE safe integer range;
no JS number conversion guarantee.

For each disjoint target group with total T and source intervals [Li,Ui],
feasible iff sum(L)<=T<=sum(U). If any group infeasible, report each
group diagnostic with target-below-sum-lower or target-above-sum-upper,
and globally_feasible=false; withhold all endpoint bounds/witnesses
including otherwise compatible groups (no feasible global allocation).
Malformed maps or inconsistent domain inputs produce refusal, distinct
from well-formed infeasible assumptions.

If all groups feasible, sharp marginal endpoints:
- lower_i = max(Li, T - (sum(U)-Ui))
- upper_i = min(Ui, T - (sum(L)-Li)).
Necessity follows from all other sources' bounds. Sufficiency witnessed
constructively: fix selected source at each endpoint, initialize other
sources at their lows, fill any residual in explicit typed source order
within remaining capacities. Each witness is an integer vector aligned
to the group's displayed ordered sources; verify each entry's bounds, sum
T and selected endpoint exactly. A deterministic baseline hypothetical
witness per group makes a full global feasibility witness by concatenation.
To attain any one endpoint globally, use its group witness and other
groups' baseline witnesses. Different marginal endpoints need not be
simultaneously attainable; do not assemble all maxima/minima into a
claimed joint solution. No witness is an estimate, inferred allocation,
recommended selection or true source distribution; only demonstrates
nonempty conditional feasible set. Structural collision flags (multiple
sources per target) and structural invertibility independent of numerical
feasibility; no actual inverse operation.

Bounds: max 128 source and 128 target categories, 1024 edges, 1 MiB raw
CLI and canonical ASCII API input, 4 MiB output. Strict UTF-8 JSON,
duplicate-key/nonfinite/malformed refusal. Reuses original standalone
620-character numeric lexical caps (620 real accepted, 621 and 623 refuse).
Existing native v6/v8 evidence has documented reverse lexical discrepancy:
623-char finite real (1. plus 621 zeros) accepted by native generic decoder
but root CLI refuses invalid_number. No native activation or fix, no full
native parity claim. API receives decoded values, not raw lexemes.
Output sanitized fixed stderr exit2 on invalid input, no partial stdout;
well-formed infeasible report is successful audit exit0.

Pinned literal sibling crosswalk.py bounded 6324-byte read; both exact
size/SHA before compile of same bytes; no sys.path resolution or pyc.
Each API entry rechecks disk. Authored harmless synthetic mismatch marker
refused before activation. No unknown source execution, compromised host
defense, source-authenticity or completeness claim.

Exact #122 parent 1751dab1aeda050b2432acd41f6d10a7ed5193a1, root Git blob
a056da58b33ca8ba78f856244b30877be5b51a52 source SHA
c59e0b6c08d0a091e56973577ba83f6c73815799a64ab385aa1d91d557259bee,
remote ZIP becb3e97706866644c23ca06058a9bffa77210a43aa712a3e5c65205b67f999b.
Observed main 9bfa15b5c3aabdf958b511450f5e258c3fde8f4c,
claim #1 comment 8253991875. Unchanged original source/tests/fixtures
reproduced only in standalone ZIP; own loose publication scope
portable_lattice/l08/reverse-mass-bounds/.

From extracted root:
```sh
PYTHONDONTWRITEBYTECODE=1 python3 -B portable_lattice/l08/reverse-mass-bounds/test_reverse_bounds.py
PYTHONDONTWRITEBYTECODE=1 python3 -B portable_lattice/l08/test_crosswalk.py
python3 -B portable_lattice/l08/reverse-mass-bounds/reverse_mass_bounds.py < portable_lattice/l08/reverse-mass-bounds/example.feasible.json
python3 -B portable_lattice/l08/reverse-mass-bounds/reverse_mass_bounds.py < portable_lattice/l08/reverse-mass-bounds/example.infeasible.json
```
API audit(request), encode(value), parse(raw). Actual feasible fixture
typed bool/int/real/string sources, target masses 5 and 4, first group's
sharp intervals [1,3],[2,4]; second group's [1,3],[1,3]. Every endpoint
has exact bounded hypothetical witness. Infeasible fixture one group
feasible, second target above sum upper; both groups' endpoint/witness
outputs withheld. Independent exhaustive bounded integer oracle (1512
cases), 100 seeded cases, 4 fixed cases, 100 permutation followups.
