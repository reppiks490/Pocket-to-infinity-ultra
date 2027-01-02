# L14-V3-B — canonical disjoint multi-range membership

Fixed offline synthetic proof of an explicitly supplied ordered disjoint set
of row ranges against the exact existing L14-V3-A Merkle root. The tree
grammar, token bytes, header/count/absolute row indices, odd-node and empty
rules remain unchanged. No new root format, raw hidden cells, spreadsheet
activation, external actions, authentication or source truth.

Fixed CLI requests:
- `{"operation":"prove","bundle":{...},"ranges":[{"start":0,"end":1},{"start":2,"end":4}]}`
- `{"operation":"verify","proof":{...},"expected_root":"<caller pinned A root>","header_tokens":["L14_..."],"selected_rows":[["L14_..."]]}`

Prover first calls actual A full-bundle validation and tree builder. Original
L14 decode validates transport, exact token grammar, typed table and
manifest hashes; A computes exact same root. Each range half-open absolute
zero-based [start,end), sorted ascending, nonempty, no overlap or adjacency
(adjacent ranges must be merged by caller), max 16 ranges, bounded row count.
For nonempty table at least one range; empty table canonical ranges=[] only,
verifies empty root not row membership. Selected rows supplied flattened in
range order and absolute index order; caller explicitly supplies exact
canonical header tokens and selected row tokens, never hidden others. No
token or raw decoded data emitted by either operation. Header/selected
tokens are reversible sensitive data, not encrypted; sibling hashes may
allow low-entropy guesses. Commitment relative to caller-pinned root, not
signature/authentication or independent completeness.

At each level, union all known child positions across ranges; supply only
missing extant sibling subtrees required for next level. Output one canonical
sorted unique (level,index,digest) frontier, no extra nodes, omissions,
duplicates, or reordering. Independent top-down oracle finds maximal
subtrees disjoint from selected positions and checks exact frontier,
independently recomputed original A root and all frontier hashes. Actual
A separate proofs for every range independently verify against same root;
union is no larger than set union of individual frontier nodes, can be
smaller because selected paths coalesce. Verification uses original A
hash grammar and exact canonical token validation, reconstructs union
using absolute leaf positions; same duplicate row content at different
indices cannot substitute proof. No arbitrary hash-tree configuration.

Bounds inherited original L14 and A: <=1000 rows, <=64 columns, <=2048
UTF-8 text bytes, <=1024-bit ints, original numeric lexical caps, <=4 MiB
transport, <=5 MiB raw/canonical verifier input; <=16 ranges, <=320 siblings,
1 MiB proof output. Canonical padded/invalid token refusal per original
L14, strict duplicate JSON keys/UTF-8/nonfinite. Signed real zero and
boolean/integer/real/string/null/empty distinctions preserved by original
exact tokens. Sanitized fixed stderr exit2 on refusal, no partial stdout.
CLI buffers bounded input, no external execution or live claim.

Both literal inert_table.py and range-proof/range_proof.py preflight
bounded exact byte sizes/SHA before compiling exact A bytes; exact A
independently loads its own reviewed original dependency. No pyc,
dynamic source path or input-selected module. API rechecks both pins.
Harmless synthetic marker in either mismatched disposable source fails
before activation; no unknown code executed. Not protection against
compromised runtime or modification of own source.

Exact #141 parent fb55ded8ae7dcccd3e5affaffe2406d9e4248163; original Git
blob ec16d060cfd33ae388249123348f5fa673381732 SHA
fcd500019cc63038ee7e2fde271a13311c788003423bee36e03b8b823dc91c2a;
A Git blob 14f54844d19fbba41163be81b6d7ed04dec6a15e SHA
aa6fd0b080ced116b0ab4888ba92546d1581566d9eaf326be8e339f90697b114,
verified remote A ZIP 5662a323f5fae915ef04fbe298249c01a3bd4a13590251c2eab8915bcfd3f732.
Observed main 9bfa15b5c3aabdf958b511450f5e258c3fde8f4c,
claim #1 comment 8254093860. Prior original/A exact source/tests/fixtures
included unchanged in standalone ZIP only; publish new loose subtree
portable_lattice/l14/multi-range-proof/ only.

From extracted root:
```sh
PYTHONDONTWRITEBYTECODE=1 python3 -B portable_lattice/l14/multi-range-proof/test_multi_range.py
PYTHONDONTWRITEBYTECODE=1 python3 -B portable_lattice/l14/range-proof/test_range_proof.py
PYTHONDONTWRITEBYTECODE=1 python3 -B portable_lattice/l14/test_inert_table.py
python3 -B portable_lattice/l14/multi-range-proof/multi_range.py < portable_lattice/l14/multi-range-proof/example.prove.json
python3 -B portable_lattice/l14/multi-range-proof/multi_range.py < portable_lattice/l14/multi-range-proof/example.verify.json
```
API prove(bundle,ranges), verify(proof,expected_root,header_tokens,selected_rows).
Fixture 5 rows, three nonadjacent duplicate-value selected positions [0,1),
[2,3), [4,5); two hidden leaf siblings; original A root
1c7a5539626df00fbf98f89f8c2bfdec7e97343440368ec0ffbd6b83d2c959ac.
247 exhaustive nonempty subsets of n=1..7, 100 seeded typed ranges and
8 fixed cases including empty, odd, whole and 1000 rows; 355 independent
full-tree plus actual A separate proofs. No raw output/activation.
