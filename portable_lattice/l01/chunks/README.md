# L01-B — partition-composable scalar schema drift

Original offline Python 3.10+ standard-library count receipt and merge
utility. Uses the pinned reviewed L01 compare for per-chunk observation.
The standalone source ZIP includes the byte-identical original L01
module; integrated repository code imports the existing sibling only.

From the ZIP root:

```sh
python3 -m portable_lattice.l01.chunks.schema_chunks < portable_lattice/l01/chunks/example.produce.json
python3 -m portable_lattice.l01.chunks.schema_chunks < portable_lattice/l01/chunks/example.merge.json
python3 -B -m unittest discover -s portable_lattice/l01/chunks -v
```

Two fixed request envelopes: produce exactly
`{"operation":"produce","chunk_id":"id","before":[...],"after":[...]}`,
and merge exactly
`{"operation":"merge","expected_chunk_ids":["id",...],"receipts":[...]}`.
Each produce returns an observed count receipt: separate before/after row
counts and per-field present, absent, null, scalar type counts and required
observed flag. All L01 scalar validation applies; raw field values are never
emitted. Field names are retained (potentially sensitive). Hashes are
SHA-256 over canonical compact ASCII JSON, sorted keys and no terminal LF;
input hash covers chunk ID and both arrays including values; receipt hash
covers receipt body without receipt_sha256. Low-entropy input hash can leak
information; these are not privacy-preserving hashes or signatures.

Merge requires exact unique declared chunk-ID inventory (1–32), complete
receipt schema, matching body digest, well-formed source hash, nonnegative
bounded integral counts with exact presence/absence/null/type/requiredness
conservation, unique sorted fields, and only recognized scalar types. A field
absent from an entire chunk contributes zero present; absent count is derived
from the complete before/after denominators for all slices. Row limits are
1,000 per side within each chunk and across the merged set; 128 distinct
fields and 128-byte names, 128-byte nonempty chunk IDs. Input bound 2 MiB,
serialized output 4 MiB + LF. Booleans are not integer counts. Invalid
schema/inputs, duplicate JSON keys/IDs, mismatched receipts or impossible
counts fail closed (fixed JSON stderr, exit 2, empty stdout).

Merge derives exactly the same L01 report as monolithic compare for the
supplied slice concatenation, using integer cross-multiplication for rates
and the same empty-snapshot behavior. Deterministic result independent of
receipt and declared-ID array order. IDs and hashes are not proof of row
disjointness, true input completeness, custody, or authenticity. An
attacker who recomputes a hash on self-consistent fabricated counts cannot
be detected by this offline merger; report explicitly marks authenticity,
disjointness and completeness unverified. There is no provider, registry,
network, external dependency, input code execution, raw-row persistence,
automated repair or statistical inference.

Synthetic fixtures and six tests include 100 randomized small monolithic
control cases, entire-field absence, empty snapshots, 29 invalid CLI
requests, deterministic order, and a deliberate recomputed-hash example
demonstrating the authenticity limitation. Source SHA is pinned in
MANIFEST.json; provenance #72 baseline 98a97504..., main b5a2ec87..., #180
landed L01 identical source.
