# L14-V3-C — proof-only union across independently verified B multiproofs

Fixed offline synthetic composition of exactly two L14-V3-B multiproofs
under the same explicitly caller-pinned L14-V3-A root. Distinct from
L14-B prover which needs complete original inert bundle: here there is no
full table input, no hidden rows, no call to complete-bundle prover or
tree builder. No spreadsheet execution, formula evaluation, provider access,
external retrieval, authenticity or historical completeness claim.

Exact request keys expected_root, header_tokens, left, right. Left/right
exact keys proof (original B proof), selected_rows (flat list of caller
supplied exact row-token lists, in parent proof range order). Common
header_tokens explicitly supplied once for both. Both actual reviewed
B.verify calls independently validate each parent's exact canonical
frontier, ranges, header and supplied selected tokens against caller root.
Require identical root, header digest, row count and columns (typed exact
metadata). No reliance on a caller-supplied verification receipt. Invalid
parent, unknown field (including full bundle), altered root, count, header,
token, range, sibling or duplicate proof node fails closed.

Use exact A hash grammar and absolute indices, not a new commitment.
Derive each parent's selected leaf digest from its supplied canonical token
bytes and actual index, record verified sibling digests, recompute selected
path parent nodes (explicit original odd rule) and verify wrapper root.
Never fabricate child/node, inspect hidden table or assume sibling hash.
Merge node maps by exact (level,index); any contradiction refused. At
overlapping selected indices the exact token row must agree, not just
decoded scalar or hash; actual B verification normally already detects
contradictory input under collision resistance. Coalesce explicit selected
index union into sorted maximal contiguous half-open ranges; adjacency
merged, overlap deduplicated, max16 ranges. Empty only for original
empty-table root. Exact union member count equals left+right-overlap;
indices not inferred from row content.

Compute actual B canonical sibling coordinates for union and use only
available verified hash nodes; a missing required node refuses, no
guess or fallback. The union is a minimal frontier for the same A tree;
verify new proof by actual B.verify with exact ordered union tokens
assembled internally. Output parent proof/verification SHA256 receipts
(canonical JSON no LF), counts, new B-compatible union proof, its actual
verification receipt and SHA256 digests. No selected/header/hidden row
tokens or decoded values emitted. Caller retaining own selected rows can
reconstruct union token order explicitly and verify output independently.
Token encoding reversible, hashes may permit low-entropy guesses:
commitment integrity relative to caller-pinned root, not authentication
or confidentiality/zero-knowledge. No proof of external row existence,
source completeness or real truth.

Bounds: original L14/A/B limits (<=1000 rows, <=64 columns, original
strict canonical token and numeric lexical limits, <=4 MiB transport);
overall 5 MiB UTF-8 wire / canonical API envelope (counts overlapping input
token copies), each parent <=16 canonical ranges and 320 siblings; merged
union <=16 ranges, <=1 MiB output. Duplicate JSON keys/malformed UTF-8,
nonfinite numeric and invalid proof/token metadata refused. Static
sanitized stderr JSON exit2 with no partial stdout. Two complete proofs
may individually have <=16 ranges yet union cap can refuse, intentionally
no relaxation.

Literal inert_table.py, range-proof/range_proof.py and
multi-range-proof/multi_range.py exact bounded sizes/SHA checked before
compiling reviewed B bytes. B independently loads exact A, A exact inert
via their same-byte loaders. No pyc/import path search or input-selected
module. API rechecks source pins. Three authored harmless mismatched
dependency marker fixtures refused before activation, no unknown code
executed. No compromised interpreted runtime defense or own-source
tamper authenticity claim.

Exact #141 parent ccc6b0dc495a14b42e481a8771bd803223cf65e9; inert Git blob
ec16d060cfd33ae388249123348f5fa673381732 SHA
fcd500019cc63038ee7e2fde271a13311c788003423bee36e03b8b823dc91c2a;
A blob14f54844d19fbba41163be81b6d7ed04dec6a15e SHA
aa6fd0b080ced116b0ab4888ba92546d1581566d9eaf326be8e339f90697b114;
B blob f4738b855535ee4cedabb9aaf1bcb6693f5df456 SHA
95fa929a0c64867fbe11ec35fd4ad1eeb345ffd253e1c43c950b64c4ac267181,
verified remote B ZIP c6d160f7199a41242a5db1ed580d75841461cd548e556ce833a76e8789d7082b.
Observed main 68e2d01c6b83d4d72a7ea6c371ce943fd99c47b9,
claim #1 comment 8254749387. Original/A/B exact sources/tests/fixtures
included unchanged in standalone ZIP only; publish new loose subtree
portable_lattice/l14/proof-union/ only.

From extracted root:
```sh
PYTHONDONTWRITEBYTECODE=1 python3 -B portable_lattice/l14/proof-union/test_proof_union.py
PYTHONDONTWRITEBYTECODE=1 python3 -B portable_lattice/l14/multi-range-proof/test_multi_range.py
PYTHONDONTWRITEBYTECODE=1 python3 -B portable_lattice/l14/range-proof/test_range_proof.py
PYTHONDONTWRITEBYTECODE=1 python3 -B portable_lattice/l14/test_inert_table.py
python3 -B portable_lattice/l14/proof-union/proof_union.py < portable_lattice/l14/proof-union/example.overlap.json
python3 -B portable_lattice/l14/proof-union/proof_union.py < portable_lattice/l14/proof-union/example.empty.json
```
API reconcile(request), encode(value). Actual overlapping fixture: 9
rows, left5 and right4 selected, 2 overlap, 7 union, coalesced ranges
[1,5),[6,9); parent frontier 3+3 siblings reduced to 2, exact root
da13402471e0e3775a0bb6d54a52c40f0c80029c61c9075dc73651edce5d3ff9.
Empty fixture 0 rows/0 siblings, same caller-pinned empty root.
Independent test full-tree/top-down frontier oracle only on synthetic
fixtures, 1245 exhaustive nonempty subset pairs n1..5, 100 seeded typed
pairs and 4 fixed, actual B.prove synthetic oracle and actual parent/
union B.verify. Explicit test full-table B.prove/A._prepare blocked while
consumer still verifies. No hidden production rows required or emitted.
