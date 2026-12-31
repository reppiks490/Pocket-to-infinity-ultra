# Lattice E02 — offline data-quality-to-document handoff

A fixed pipeline, not a generic runner. From two UTF-8 JSONL snapshots and
explicit field contracts, independently quarantine malformed rows, compare
observed flat schema, count missingness/co-occurrence for selected after
columns, create a static accessible data dictionary, and export/check a
lossless inert encoded table of contract and observed counts. The five
reviewed components are unmodified source files from exact L20 source ZIP
SHA-256 `795ad8e306314420bcdf122aa1f988ca008cf1360b34a767742daad5c772ba4f`.

## Run

Extract the self-contained E02 source ZIP to a fresh trusted folder.
From that folder's root (not inside e02), Python 3.10+:

```sh
sha256sum -c portable_lattice/l01/e02/SHA256SUMS
python3 -B -m unittest -v portable_lattice.l01.e02.test_quality_handoff
python3 -B -m portable_lattice.l01.e02.quality_handoff < portable_lattice/l01/e02/example.json
python3 -B -m portable_lattice.l01.e02.quality_handoff < portable_lattice/l01/e02/example.json | cmp - portable_lattice/l01/e02/example.expected.json
```

Actual CLI reads stdin only, emits canonical ASCII JSON and final LF,
exit 0. Invalid/cap-refused input exits 2 with fixed error on stderr and
no partial output. Pin/invariant failures also exit 2. API:
`portable_lattice.l01.e02.quality_handoff.run(raw: bytes) -> dict`.
No installation, network, credential, provider, spreadsheet application,
arbitrary execution/dispatch or registry changes. Run the known source in
a trusted Python import environment; file pins are integrity checks, not
a sandbox or protection against an already-compromised interpreter.

Input envelope exactly `before_jsonl` and `after_jsonl` (JSON string
values containing literal UTF-8 JSONL text), and `fields` (1–32 field
contracts, unique names; name/type/description strings, required boolean,
optional unit string). L13 validates metadata and controls; L01/L06 retain
strict flat scalar limits. CLI envelope cap 2 MiB; output cap 4 MiB.
L16 physical LF/CRLF lines are hashed exactly, except outer envelope JSON
escaping is decoded before the UTF-8 hash. Arbitrary invalid UTF-8 bytes
cannot be represented by this text-only envelope. L16 malformed inner
JSONL rows quarantine with explicit line receipt, while malformed outer
JSON, invalid contracts, oversized inputs, too many accepted rows and
accepted records outside later component bounds fail closed (no silent
dropping or coercion). In particular L16's larger integers cannot bypass
L01's portable exact range. L01 and L06 permit at most 1,000 accepted rows
per snapshot; L06 selected after columns capped at 32.

## Fixed stages and receipts

1. L16 before and after quarantine: independent LF physical line/hash and
   count-conservation recheck. Actual output hash includes the complete
   L16 result (including accepted rows), but public-style result is a
   separate redacted projection of accepted line digests, rejection
   reasons/line digests and canonical accepted-payload digest. No accepted
   or rejected scalar values echoed by this projection.
2. L01 comparative schema: exact accepted before/after rows, counts,
   observed types and absence/null rates; verify count conservation.
3. L06 selected after columns: exact state counts and pairwise matrices.
   Cross-check each selected column with L01 after field occurrence/type
   counts, including contract fields absent from both snapshots. Reconcile
   pattern multiplicity, pair denominator and margins.
4. L13 dictionary: caller declarations versus observed counts, accessible
   static HTML and tabular text. Recheck metadata/count consistency,
   absent vs null, observed-required and observed-nonnull flags, artifact
   byte hashes. Declared type labels are not validated against data.
5. L14 encode and decode the fixed dictionary summary table. Fields:
   name, declared type, unit, contract required, observed required,
   observed non-null, denominator, absent, null, observed, unobserved.
   Long descriptions remain in the dictionary rather than the bounded
   transport table. Validate exact canonical decoded table equality,
   encoded table and transport hashes, and inert token shape. The transport
   is encoded CSV, not a formula-safe human-readable rendering; never paste
   decoded raw strings into a spreadsheet interpreter.

Each stage receipt records input_sha256 of the actual supplied raw JSONL
bytes or canonical API argument JSON; output_sha256 of complete actual
canonical component result; result_sha256 of disclosed result; and
output_disclosed (false only for both quarantine projections). Canonical
receipt JSON uses sorted keys, compact separators, ASCII escape sequences,
finite values and no newline. Exact envelope_sha256 hashes original
transport. The sample deliberately includes malformed duplicate/nested
rows, null and absent keys, zero/empty/false observed values, formula-like
and literal HTML-looking field names. The latter appear escaped in HTML
or inert tokens in encoded transport. Tests independently replay all
seven stage inputs/results to compare actual hashes, parse HTML, check
the inert round-trip, and test invalid input and injected downstream
mismatch refusal.

Coverage flags are independent: partial_source_rows means rejected
physical lines exist anywhere, no_accepted_rows means neither side has
accepted rows, and no_before_rows/no_after_rows identify empty accepted
sides separately. Both partial and empty may be true. Counts concern
accepted input only, not provider completeness, actual record identity,
schema contract validity, type conformance, or source representativeness.
`observation_only: true`, `external_completeness_verified: false` and
`declared_type_validity_verified: false` make the scope explicit.

The report includes field names, caller contract metadata, counts, and
hashes; these can be sensitive. Only synthetic example/results are included.
HTML is a static text artifact, not launched or deployed. The output hash
is consistency evidence, not proof of authenticity or access permission.

## Provenance and next owner

Base `daefae5d82e2f06337748607a132e0c2f0482b16`; issue #1 claim
8244031983. Source pins: L01 #72, L06 #124, L13 #136, L14 #141, L16 #83;
combined L20 #150. E01 #88 covers a different fixed temporal and keyed
comparison pipeline. E02 only adds a quality-to-document handoff; no
existing component code, registry or deployment changed. The exact
five component modules are included in the ZIP for standalone execution,
and pinned by size and SHA before E02 calls. Repository-native operation
requires the reviewed dependency sources present at exact pins; do not
claim merged integration or a live tool based on the standalone ZIP.
Owner's existing release/licensing decisions apply; newly authored project
code, no copied external implementations. Next: shared integration lead
independently read back exact files/ZIP, replay tests and select integration.
See MANIFEST.json and VERIFICATION.json.
