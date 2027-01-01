# L17 V4-F — physical JSONL and nominated graph row-array binding
Fixed synthetic offline read-only evidence consumer. L16-C verifies complete
caller supplied source bytes and physical record inventory through multiple
actual checkpoints. L17-G verifies explicit graph-declared row-array content
digests, typed FK checks and syntactic route support. Both can be valid without
the same ordered accepted records. This companion binds one caller explicitly
nominated content-bound graph dataset to the complete supplied accepted
physical row array. No inference of identity, file provenance, source truth,
actual lineage, execution, authority, authorization, automatic action or
privacy. No real archive access, network, provider, installation or deployment.

Input exactly {custody,graph,dataset_id,rejection_policy}. Each child exactly
{request,receipt_sha256}, complete original C or G request and SHA256 of
complete actual canonical compact sorted ASCII JSON receipt WITHOUT LF.
Explicit dataset_id must already have a content-bound row array in actual
G. Unbound or nonexistent refuses rather than inventing data. Caller
rejection_policy exactly strict_no_rejected or accepted_only. C source
canonical base64 explicitly supplied, byte SHA recomputed, max 256KiB,
0..256 physical lines, 0..128 accepted rows. G original canonical wire
<=524288B and <=128 total declared row-array rows. Outer raw/canonical
<=4MiB. Original C limits retained. Strict UTF8, duplicate JSON key refusal,
finite real numeric tokens <=512 chars, int lexical length<=17 and outer
integer -0 refused (narrower transport). All C metadata recursively excludes
float tokens; inner source values are opaque base64 until parsed in original
quarantine. No arbitrary file/path/dispatch.

Seven immutable literal reviewed runtime source lengths and SHA verified
before either producer activation. Compile exact checked C/G/root quarantine
buffers; original C/G fixed source gates retain their validated dependency
closure. Source refs/blobs/size/SHA in SOURCE_PINS; exact L07 native-equivalent
root source fetched from #123 origin, not a loose original dependency write.
Trusted OS/interpreter/stdlib, not a hostile runtime sandbox. Actual C/G
audit APIs recomputed, original complete caller receipt hashes checked,
actual source and full line inventory hash, actual G graph array digest domain
and full content-bound array digests independently checked.

Direct physical LF splitting, exact byte offset, length, SHA, final LF flag
and accepted/rejected reason recomputed against actual complete C line
inventory with exact original quarantine classifier; CRLF, multibyte UTF8
and final unterminated accepted lines stay exact. No phantom terminal row.
Preserve physical order and duplicates, not multiset-only comparison. Every
accepted source row must meet original G/L07 flat portable scalar bounds
(<=64 fields, name<=256 Unicode chars, value string<=4096 chars, integer
within ±(2^53−1), finite reals). Refuse unsupported rather than drop or coerce,
including under strict policy. No inferred key, row identity or pairing.

If strict_no_rejected and any rejected physical line, withhold equality and
observed row-array digest, retain counts and actual G path counts. Otherwise
compare complete ordered accepted row array to the literal nominated G
array using canonical UTF8 sorted-key compact JSON, no terminal LF; separate
domain from raw source bytes. Independent type-tagged row sequence comparison
checks exact equality including binary64 signed zero, bool/int/real/text,
null vs absent and duplicate order. Output disposition bound only if
nonempty accepted and exact equality; mismatch if nonempty accepted but
unequal; withheld_zero_accepted when no accepted rows even if declared
empty exactly equals; withheld_rejected for strict rejected input. Empty
equality is descriptive only, never positive binding. Separate graph path
classes unchanged even when mismatch/withheld; never imply actual lineage,
route qualification beyond G, source authenticity or permission. Output only
request/receipt/source/inventory/row-array digests, anonymous counts,
policy/status flags and actual aggregate G path counts (not dataset names,
field names, row ordinals or values). Digests can be guessable; only synthetic
non-sensitive tests are supported by this qualification.

Falsifier: same accepted two-row typed multiset, reversed declared array
still produces genuine G all_checked_pass and same counts but exact ordered
content mismatch. Duplicate and signed-zero, bool-int-real shifts each
mismatch; null/absence and CRLF/UTF8/final line preserved; accepted-only
versus strict rejected; both arrays empty no positive binding. Independent
six seeded typed order checks, 128 accepted /129 refusal, 256 physical
/257 refusal, unsupported accepted scalar, stale receipt, unbound nomination,
invalid lexical input and seven valid-request benign marker dependency
refusals. Actual existing C/G receipt producer operations not counted as
new upstream tests, no new method credit outside seven new tests.

Replay:
    P=portable_lattice/l17/physical-row-lineage-binding
    sha256sum -c "$P/SHA256SUMS"
    python3 -B "$P/test_binding.py"
    for x in ordered-bound reversed-mismatch rejected-strict empty; do
        python3 -I -B "$P/physical_binding.py" < "$P/$x.json" | cmp - "$P/$x.expected.json"
    done

Local preregistration, exact #146 parent f3949aec79858a7a45df3f50ce64e040eea423f9,
original C #83 5dcdb556af17d64d2c27f2475dfe4f87fc5c7422,
observed main 011cbe27458cff3c8bfc8f6a593c21090e6f4c08. No public claim or write.
