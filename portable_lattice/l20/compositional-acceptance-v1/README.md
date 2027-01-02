# L20-V3-A · fixed six-family executable compositional acceptance
Claim #1 8252788733; observed main
308fc681f69ad26e5038592bbbd27c9d75911340; #150 parent
7e1aff0a0848a0f94c84d41c9d28236e879e168a. First slice of proposed
19-family acceptance, **6/19 actually executed**, not complete
portfolio integration. Fixed Python offline CLI, no runtime registry
or dynamic dispatch. Existing component modules unmodified.

## Explicit capability boundary
The original L16 quarantine accepts flat scalar JSONL rows only.
It cannot ingest nested JSON objects directly. This workflow uses
strict framed JSONL: every physical line must be an object containing
exactly one text field, document_json, whose value is a strict nested
JSON object string. No reinterpretation of rejected raw records:
any quarantine rejection or wrong frame envelope refuses the whole
run before projection. Physical line hashes, order and counts
are verified independently. Inner duplicate keys, nonfinite numbers,
unsafe integers, malformed input and invalid Unicode refused.

Six stages:
1. L16 exact physical JSONL quarantine; no raw record emission here.
2. L15 exact nested typed-path shape comparison; original modules
   measure document presence and structural type counts.
3. New typed flattening adapter: explicit ordered field path segments
   {"key":"literal"} or {"index":0}; output names unique. Reject duplicate
   path/name, prefix collisions, contradictory container kinds, unmapped
   scalar leaves and unrepresented nonroot empty objects/arrays.
   Empty root objects and missing paths are supported. Independently
   rebuild each original document, compare exact typed canonical values,
   and verify L15 observed path type/presence counts.
4. L01 exact flat schema drift and L06 observed missingness, verify
   structural type/absence/null counts against flat schema and pair margins.
5. L13 static dictionary of supplied declarations and observed counts;
   verify artifact hashes, count conservation and declarative metadata.
6. L14 encode/decode both full projected tables, with a presence Boolean
   and value cell per declared column. Absent uses false/null, explicit
   null uses true/null. Preserve row order, duplicates, Boolean versus
   integers/reals, signed real zero and typed null. Verify decoded typed
   table and reconstructed full nested documents exactly. L14 supports
   text <=2048 UTF-8 bytes, narrower than some earlier stages: explicitly
   refuse unsupported transport without truncation or partial output.

All successful stages expose explicit input, full-output and disclosed
result SHA-256 hashes. The receipt marks the six executed source families
and thirteen unexecuted families explicitly. Observed schema does not
verify declared type contracts. Neither hashes nor inert encoding are
privacy or authenticity. The two reversible table transports contain
synthetic accepted source values, not an anonymized output; never
publish private records. No provider completeness, source truth,
production, device or browser qualification.

Limits: 512 KiB raw composite input, max200 accepted framed documents per
snapshot, 32 explicit mapped fields (64 L14 columns), underlying pinned
component limits apply, 4 MiB canonical output bound. Projection supports
nonempty nested objects and arrays containing mapped scalar leaves
only; no empty nonroot containers, shape-changing mappings or omitted
leaves. A refusal produces a generic machine error code and no stdout.
A direct nested source line is rejected; framed transport is a distinct
declared format, not a general-purpose nested quarantine.

## Reproducibility
Exact sources from frozen E02 #162 commit 43f945535dd97e478bd4f4fbadc0cf170d3c1d1a
and L15-E #147 commit b71d2335c652277c394ef2c09b92d1f946ce3c12;
source archives length/SHA/Git blob/CRC verified from saved GitHub originals.
Seven exact module hashes (six family modules plus E02 invariant helpers)
are checked against a literal pinned SOURCE_PINS.json before imports.

From clean ZIP extraction root:
```sh
sha256sum -c portable_lattice/l20/compositional-acceptance-v1/SHA256SUMS
python3 -B portable_lattice/l20/compositional-acceptance-v1/test_slice_a.py
python3 -I -B portable_lattice/l20/compositional-acceptance-v1/slice_a.py < portable_lattice/l20/compositional-acceptance-v1/example.json > /tmp/slice-a.json
cmp /tmp/slice-a.json portable_lattice/l20/compositional-acceptance-v1/example.expected.json
```

Seven initial acceptance tests preceded the implementation; six failed
because the CLI was missing, one insufficiently specific return-code
assertion passed (retained initial red transcript). After implementation
all seven passed, plus two independent transport/path controls. A tenth
narrower transport-domain test was red first, then verified explicit
refusal. Ten final test methods, one exact fixed composite CLI fixture.
No separate count credit for the twelve stage receipts or inherited
component methods; this is one composed candidate and six family
invocations, not a portfolio-wide release. No installs, network/provider,
credentials, MCP, generic dispatch, trade, deployment or runtime changes.
