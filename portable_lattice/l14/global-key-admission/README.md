# L14-P · Global typed key admission from checked row partitions

A fixed offline consumer for the actual L14 row-chunk transport and actual L07 foreign-key audit. It tests relational integrity in the complete supplied global namespace, rather than adding up partition-local qualification. No join, mutation, inferred columns, actual identity, credential access, external service, source truth or execution authorization.

`python3 -I -B portable_lattice/l14/global-key-admission/global_key.py < input.json`

Exact input object:
- `bundle`: original L14 ordered split output, including manifest and all chunks.
- `expected_table_sha256`: caller's exact lowercase table digest (canonical compact ASCII JSON, without LF).
- `parent_column`, `child_column`: distinct explicit zero-based column positions; no automatic mapping.
- `local_stdout_sha256`: ordered array of actual L07 canonical JSON stdout digests INCLUDING LF, one per original verified chunk. Local request is always `{parents:[{id: projected_parent}],children:[{ref: projected_child}],parent_keys:["id"],child_keys:["ref"]}` for every supplied row in that chunk.

The three unchanged runtime dependencies in SOURCE_PINS.json are preflighted by exact literal sizes and SHA256, staged from held bytes in a temporary tree, and called only through the actual fixed L14 assembly and L07 CLI entrypoints. L14 verifies all child token receipts, ordinal coverage and full typed table digest. The separately supplied caller hash must match. Each local L07 receipt must match its caller pin; actual global L07 audit runs on all assembled rows. Independent complete typed-scalar oracle checks each actual full local/global report, including every status, parent index, duplicate group and count. Integer/bool/float/text and signed binary64 zeros stay distinct; null is never a key. Rectangular supplied cells cannot be absent. No raw values, record identifiers, actual group indices or row-level outputs are returned; counts and caller/request digests are not privacy or authentication proof.

Output: row and partition counts, local qualified partition count, local/global count partitions, complete local→global parent and child status transition matrices (conserved row and column margins), cross-partition duplicate-group count, explicit `local_qualified` and `global_qualified`. Empty table is `empty`, both qualifications false; otherwise `global_qualified` or `global_failed`. All parents must be globally unique and all child references valid to qualify. Cross-partition orphan→valid may make global qualification true even when local fails. This is a supplied static relation, not a release approval, truth claim or repair.

Example falsifier: local receipts are identical for both chunked models. Integer 0, false, float 0.0, integer 1 give four global valid references; changing only the second chunk 0.0 to integer 0 gives two globally ambiguous, two duplicate parents, one cross-partition duplicate group. Missing/reordered chunks, wrong root/pin, unsupported scalar, changed source or malformed input refuse, exit 2 with fixed sanitized stderr, no partial stdout. 256 rows, 16 chunks, 1 MiB raw/canonical outer and fixed invocation cap; trusted OS/interpreter/stdlib and temporary filesystem, not a hostile-code sandbox.

From a clean source root, materialize the exact existing source paths listed in SOURCE_PINS.json, then run:
    sha256sum -c portable_lattice/l14/global-key-admission/SHA256SUMS
    python3 -B portable_lattice/l14/global-key-admission/test_global_key.py -v
    for n in distinct duplicate cross_partition empty; do
      python3 -I -B portable_lattice/l14/global-key-admission/global_key.py < portable_lattice/l14/global-key-admission/$n.json | cmp - portable_lattice/l14/global-key-admission/$n.expected.json
    done

Nine new test methods, 12 independent seeded small global multiplicity controls, 256 rows/16 chunks bound, exact refusal and three dependency drift controls. Four fixed CLI fixtures. Prior source evidence not recredited. No native route, main adoption, independent peer review, install or deployment implied.
