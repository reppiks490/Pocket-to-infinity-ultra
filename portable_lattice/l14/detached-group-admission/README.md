# L14-V4-H — detached nominated-group admission

Fixed offline synthetic consumer of one existing L14-G partition report,
without parent or remainder tokens. Original G needs actual parent B
proof and all parent-selected rows, incl designated residual. H verifies
only one nominated G group against caller independently pinned report,
root, parent proof/receipt SHA labels, explicit parent/residual/group
ranges and group ordinal. This is a verifier-side data handoff check,
not actual sharing, a new proof, original G reexecution, parent proof
reverification, source authenticity, anonymity or confidentiality.
No spreadsheet execution, hidden row recovery or external operation;
synthetic non-sensitive fixtures only. Inert token encoding is reversible.

Exact request {partition_report,partition_receipt_sha256,expected_root,
expected_parent_proof_sha256,expected_parent_receipt_sha256,
expected_parent_ranges,expected_residual_ranges,expected_group_ordinal,
expected_group_ranges,header_tokens,selected_rows}. All hashes lower
64-hex; G report digest is SHA256 of canonical sorted compact
ASCII-escaped JSON WITHOUT LF. Caller expected parent/residual/group
ranges are canonical sorted coalesced half-open original absolute
ordinal ranges; explicit residual may be empty. Caller independently
pins all above; no source truth inferred from a self-supplied digest.
Header tokens and selected row token arrays only for nominated group
in exact increasing range order. No tokens for other groups, residual
or original hidden rows accepted as extra input. Typed original
canonical tokens including bool/int/real, signed zero, null and empty
string retained unchanged, no formula evaluation or absent-value
imputation; original L14 requires rectangular rows.

Structural verification of exact G report schema and fixed scope,
flags, pinned root/parent hashes, original counts, independent
canonical ordinal group memberships disjoint/nonempty/subset of
caller parent, explicit residual and covered union exactly partition
parent, unique group ordinals/label digests, complete vs partial flag,
each embedded proof/receipt metadata/digest exact and independently
canonical minimal frontier coordinates (same sibling coordinate
digests cannot contradict). Full declared partition requires union
proof/receipt hashes equal original parent labels. Partial parent
proof cannot be reverified from report labels. These structural checks
do NOT verify other group or covered-union sibling bytes, tokens,
parent proof or actual G execution. No assertion they really derive
from a trustworthy producer. Caller independently manages report pins.

Actual pinned B.verify runs only for nominated group exact proof and
provided selected tokens against explicit root; actual canonical B
verification receipt must match G embedded one. Independently
recompute same selected group original A binary header/leaf/pair/odd/
root framing from those supplied exact token lines and proof sibling
hashes; original absolute row indices and count bound. Other group
memberships not reverified. No full-bundle B.prove or G activated
in production, no arbitrary code/path. Three literal exact B/A/inert
source length/SHA preflight before same-buffer B compilation; B/A
nested source checks. Trusted interpreter/stdlib/OS not hostile
sandbox. Exact original G source included **test-only** and SHA
checked before actual synthetic fixture generation (not runtime);
standalone test explicitly replays production from only 4 runtime
files with no G source.

Report only anonymous counts/flags: original count, parent declared
selection, nominated verified count, other-group unverified count,
residual unverified count, original hidden count, all other rows
unverified count; exact conservation. If nominated group all declared
parent rows, flag that exact declared relation only, not verification
of original parent proof. No actual caller hash/root, raw token/ID/
label/ordinal values, new witness, implied hidden equality or
authenticity emitted. No actual sharing, provider/native/registry/
host/main activation, merge or deployment.

Falsifier actual pinned G parent indices0,2,4 groups0 and4, residual2;
equal tokens at all positions. Swapping two valid B group proof
records and rewriting their group ordinal/recomputed G digest cannot
satisfy independently explicit group0 ranges. Missing residual or
count/proof-hash changes with recomputed report digest refuse;
different root, bad selected tokens/typed ordinal and stale receipt
refuse. Full declared partition still leaves other group unverified.
Eight actual new methods incl12 independent seeded original-value/
set-count controls, actual1000-row/eight-group fixture, isolated
production no-G run,1MiB raw/+1, three valid-input dependency tamper
before/after/restoration controls, two exact CLI fixtures. Test-first
red missing new entrypoint. No upstream method counted again.

Caps original L14/A/B/G:1000 rows/64 columns,16 ranges/320 sibling
records per embedded proof,8 groups,1MiB total raw/canonical input,
1MiB output incl LF, strict UTF8 duplicate keys and original lexical
numeric rules. Malformed/changed receipt/ordinal/root/token or
dependency refusal exit2 sanitized stderr/no partial stdout.
From own extracted directory:
`python3 -I -B detached_group_admission.py < partial.json` or full.json;
`python3 -B -m unittest -v test_admission`.
Exact immutable original G #141 0a8740231b8a6e9b319118947ccbc87adf769410,
ZIP SHA 5bfac8e807dab0989025848702c0d90a01401e7f013c8dded09a6910f27d2bcc,
main8eccbf8accd75897d6ab3f2a793e264984e1e885. Local prereg only, no
GitHub claim/write until reviewed; all original dependencies unchanged,
embedded source ZIP only.
