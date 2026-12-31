# L13-V3-A — evidence-backed schema contract checker

Actual supplied scalar JSONL, not a dictionary built from reported margins.
Input exact source_base64 (canonical padded standard base64), source_sha256
(SHA256 exact original bytes), accepted_sha256 (SHA256 canonical JSON of
actual original L16 accepted array including line, exact physical line hash
and parsed record), contract. Canonical JSON uses UTF-8 sorted keys compact
separators no nonfinite numbers and no terminal LF. Recompute original L16
quarantine from supplied bytes; both supplied pins must match. These digests
bind supplied observations, not source identity, external completeness,
authenticity, encryption or authorization.

Contract exactly fields (1..32 declarations) and unknown_fields (allow or
reject). Every field exactly name, types (nonempty distinct subset of boolean,
integer, real, string), required (bool), nullable (bool). Required absent is
a violation, null disallowed unless nullable, observed nonnull scalar must
match a declared type. Optional absent satisfies its declared opportunity;
nullable doesn't make an absent required key valid. Unknown fields allowed
or violated by actual presence, even unknown null. No coercion, inference,
expressions, repair, imputation or migration. Literal Unicode identities
remain distinct; declarations nonblank with portable text constraints.

Every accepted record participates: actual reviewed L01 compare(empty,rows)
and L06 report(rows,declared columns), independent counts check L01 observed
types/presence/null and L06 declared margins/patterns, digest exact full
producer results. No silent drop if L16 accepted a value outside stricter
L01/L06 domain; whole request refuses. No known accepted rows => conformity
unknown. Any quarantine => supplied_source_conforms false even if accepted
rows all conform. Every violation counted per field and per physical record;
overlapping row violations preserved, valid+invalid accepted rows conserve,
accepted+quarantined lines conserve. Per-field opportunities = accepted rows
for declared fields and present occurrences for unknown fields. Every field
entry includes exact scalar counts, opportunities, conforming opportunities,
and reason counts. Capped 64 violation witnesses (physical ordinal, line hash,
field, reason, observed kind) and 64 quarantine witnesses (ordinal/hash/reason)
with exact omitted counts and complete reason totals. No row values or raw
source lines returned. Field names are literal and may be sensitive; synthetic
test data only.

Static accessible HTML table mirrors field contributions (scoped row/column
headers, caption, escaped JSON-literal field names), content digest. No script,
external assets or browser validation claim; a semantic HTML parser test
checks headers, caption and markup escaping.

Bounds: raw CLI 4 MiB inclusive; original L16 2 MiB supplied JSONL, max 10,000
physical lines and other original lexical limits; actual original L01/L06 max
1000 accepted rows, 128 combined declared/observed fields, 32 declared fields,
128 UTF-8 bytes per field name, 4096 per string value, exact safe integers,
1 MiB canonical row budget (original L06), finite values; output canonical
JSON 4 MiB. Invalid transport, schema, source digests or producer domain cause
exit 2 sanitized JSON stderr, no output. Ordinary record violations produce
a successful diagnostic receipt (not a passing contract).

Two discriminators: identical L06 availability margins can have all rows
valid vs none when scalar kinds differ. Identical L01 type margins AND L06
missingness patterns can still mean zero or one valid row when two field
violations occur on different vs same records. Thus row validation not inferable
from independent margins. Actual tests use separate per-record Python oracle,
40 seeded comparisons; 18 methods total, one fixed CLI fixture (HTML companion
from same fixture not separately credited). Test-first missing CLI observed;
no semantic-red claim for initial missing code. Benign altered dependency
marker refused, strict transport, source hash, quarantine, unknown/nullable/
required, type/row/dimension limits, unicode, exact 4 MiB boundary, witness
caps and semantic HTML escaping.

Three exact literal reviewed standalone source files read once, SHA checked
all before any activation; compile and activate only those bytes in fixed
inert private identities, no source reread, arbitrary module search, input
code, or cache. Recommended fresh CLI -I -B. Not a sandbox for adversarial
interpreter, stdlib or arbitrary files.

Claim #1 8253402797, PR #136 exact parent
6d43fb3bba87c40ff2782acfa882d82dd90e35fe, observed main
2e89624e4866a340f5280d220dfc602ffef7d58e. Exact remote Git blob pins listed in
SOURCE_PINS.json. All three untouched reviewed dependencies only in standalone
ZIP, not proposed loose overwrites.

From fresh extraction root (Python stdlib):
  sha256sum -c portable_lattice/l13/contract-check/SHA256SUMS
  python3 -B portable_lattice/l13/contract-check/test_contract.py
  python3 -I -B portable_lattice/l13/contract-check/contract_check.py < portable_lattice/l13/contract-check/example.json | cmp - portable_lattice/l13/contract-check/example.expected.json
No native/registry/host/production, external writes, or deployment claims.
