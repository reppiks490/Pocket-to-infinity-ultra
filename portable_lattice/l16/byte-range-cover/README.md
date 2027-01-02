# L16-V3-E — detached exact byte-range cover from verified physical lines

Fixed synthetic offline consumer of actual L16-V3-D selective raw physical
line membership against a caller-pinned root. Unlike proof union/subsets in
L14 or L05-E caller-anchored chain mapping, this performs no Merkle algebra,
new proof generation, chain comparison or materialization of hidden bytes.
It answers which absolute byte offsets in an explicit requested range can
be evidenced by **already disclosed and verified whole physical line bytes**,
and returns exact hashes for available contiguous slices, withholding missing
gaps. No raw source or slice bytes/base64/values emitted; no recovery of
unprovided bytes, authenticity, repair, external completeness, persistence,
provider, registry/native or deployment.

Exact input {physical_request,verification_receipt_sha256,ranges}.
physical_request is exact original D verify-only object:
operation="verify", expected_root, proof, selected_raw_lines. Actual D.verify
recomputed; expected canonical verification receipt SHA256 (compact sorted
ASCII JSON without trailing LF) required, actual D root/proof digest/selected
counts matched. Only original D selected raw physical bytes supplied;
never request hidden or whole source, never invoke D.prove/C.audit here.
Independently recheck all selected line order, absolute offset/length/SHA,
canonical base64, LF termination/nonempty physical geometry, adjacent selected
offset continuity, and exact original root classification of each **whole**
disclosed line, including rejected reason. Do not parse arbitrary slice as
JSON/UTF8 or claim slice classification; metadata status refers to its
whole physical line under D.

ranges is 1..8 distinct caller-named disjoint absolute half-open byte
ranges {range_id,start_offset,end_offset_exclusive}. Literal nonblank name
≤128 UTF8 bytes, no Unicode Cc/Cf/Cs/Zl/Zp; unique names. Exact integers,
0≤start<end≤committed total for nonempty source, overlap refuses, adjacency
allowed and caller order retained; no arbitrary reordering/offset inference.
Empty committed source requires exactly one explicit range [0,0), returns
empty_scope and exact empty SHA (not fabricated data). Nonempty zero-width
range invalid. Offsets are bytes, not codepoints, records, elapsed time or
semantic document units; may begin/end inside UTF8 multibyte, CR/LF pair,
rejected input, or final unterminated line.

For each requested range, intersect with selected verified physical-line
byte intervals; exact fragments with original 1-based line ordinal,
absolute start/end/length, line-local byte start, slice SHA256, original
whole-line SHA/classification/reason/LF flag. Adjacent covered fragments
coalesce into contiguous covered runs with incremental exact SHA over
corresponding disclosed slices (not a hash of hashes). Missing offsets
become explicitly unverified gaps with lengths only, no hidden byte hash.
Ordered run/gap partition exact, conservation covered+unverified=requested,
no bridging gaps. requested_range_sha256 available iff range has complete
proof-backed byte cover (empty case exact empty SHA); partial/none returns
null, no concatenated digest across gaps. Covered runs only informed by
actual supplied bytes, not hidden-source Merkle sibling labels. Overall
aggregate requested/covered/unverified bytes conserve, disjoint ranges
avoid double-count. Distinct requested-range statuses complete, partial,
none, empty_scope. No omitted line inferred or raw bytes disclosed.

Only if caller explicitly requests complete full header range [0,total)
and all its bytes supplied/verified, compute range SHA from those disclosed
fragments, check exact equality to committed header source SHA. If mismatch
refuse entire request. full_range_digest_matches_committed_source_hash true
then, null otherwise (even if several separate queries together might cover
all bytes; no automatic source claim). D selective receipt's
whole_source_verified=false and source_authenticity_verified=false preserved:
the narrow digest equality is internal consistency of explicitly supplied
complete byte range relative to caller header, never source authority,
external completeness, actual persistence or intended identity. A caller
can supply self-consistent arbitrary roots and bytes. Synthetic falsifier
constructs an internally valid pinned D root that commits header SHA not
equal to the complete selected bytes; D membership alone verifies, but
the explicit full-range digest check refuses. Partial cover still must
not claim full-header consistency. Hashes and offsets may disclose
guessable source data; synthetic/non-sensitive only.

Bounds inherited D root source ≤2MiB, 10,000 physical lines, 64 selected
lines, 896 sibling coords, aggregate selected bytes≤2MiB. New outer raw/
canonical request ≤8MiB incl selected base64/proof, output ≤1MiB incl LF,
1..8 disjoint ranges, ≤512 fragments and ≤520 gaps across queries, runs
≤fragments. Aggregate requested bytes≤committed total; actual query
slice/run hashing consumes at most twice covered bytes (≤4MiB), selected
line rechecks at most original selected 2MiB before original D/root checks.
No unbounded data expansion or reconstructing an unknown whole buffer.
Duplicate JSON keys, malformed UTF8, JSON decimal/exponent/-0 metadata,
invalid offsets/names/overlap/root/receipt/caps sanitized stderr exit2,
no partial stdout. Valid diagnostic exit0 not actual source recovery.
All five exact literal source lengths/SHA preflight before executing held
D bytes; its C/B/A/original fixed source loaders independently validate
same reviewed closure. API rechecks disk pins. No arbitrary source
search/code, dynamic dispatch, install, network or provider. Trusted
interpreter/stdlib/OS and entrypoint assumed; not hostile runtime sandbox.

From extracted source root:
```sh
sha256sum -c portable_lattice/l16/byte-range-cover/SHA256SUMS
python -B -m unittest -v portable_lattice.l16.byte-range-cover.test_byte_cover
python -I -B portable_lattice/l16/byte-range-cover/byte_range_cover.py < portable_lattice/l16/byte-range-cover/example.json | cmp - portable_lattice/l16/byte-range-cover/example.expected.json
```
Fixed fixture uses exact previously published D verify fixture six-line
30-byte committed source, four selected ordinals 1,2,4,6 (21 bytes).
Explicit [7,11) CRLF + rejected invalid UTF8 adjacency fully covered,
[11,29) hidden gap+selected fragments partial, [29,30) final byte complete.
Aggregate23 requested,14 covered,9 unverified; middle requested range SHA
null, no full-range digest consistency claim. Eight new test methods,
100 independent dense byte-position small oracle cases, partial UTF8 and
CRLF seams, gap and exact adjacent hash, malicious self-consistent header
full-range refusal, empty source, actual D CLI receipt, real 64 selected/
8 disjoint ranges and 2MiB source/overlong selected line, 8MiB raw/+1,
five changed/missing dependency refusals. Prior D/C/B tests and proof
generation for synthetic fixture not new method credit.

Claim #1 8256990736, #83 exact parent d857c82452350ea28c2d9b0d5919728c914b0f86,
observed main4621cbe6a8ea23f735aaae3d8e8162be40285c66. Source-only synthetic
proof consumption, no real data, installation, native registry, merge/deploy.
