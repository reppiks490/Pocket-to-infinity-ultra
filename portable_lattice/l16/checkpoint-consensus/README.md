# L16-V3-C — exact same-source multi-seam checkpoint consensus

Fixed synthetic offline consumer of exact L16-V3-B prefix-rehash resume.
A proves one supplied chunk manifest; B validates one caller-supplied
checkpoint and prefix/suffix replay. This independently binds up to four
distinct seam requests to ONE explicit caller-supplied byte string, compares
their full actual B results to actual original monolithic L16 and independent
physical line segmentation, and explains committed versus pending state at
each seam. Distinct from A2 flat contract/membership and L15-C nested document
support downstream using one resume. No storage resume/persistence proof,
missing-byte reconstruction, external completeness, source authentication,
provider calls, generic dispatch, native registry or deployment.

Exact request:
- source_base64: one explicit canonical standard padded base64 source,
  independently decoded in common original-root domain only.
- source_sha256: lowercase SHA256 exact supplied bytes.
- seams: 1..4 exact objects {resume,resume_receipt_sha256}. Resume is complete
  original V3-B request **without operation**: prefix, checkpoint, total_bytes,
  source_sha256, suffix_bytes, suffix_sha256, suffix_chunks. Receipt SHA is
  canonical entire actual V3-B report. Prefix cursor must be unique across
  entries; 0 and source end valid (empty source only one unique seam).
  Input seam order may differ, output sorted by cursor. No auto generation of
  checkpoints in C; caller invokes known B operations separately.
All canonical JSON digests sorted compact ASCII JSON without final LF. Every
chunk independently checked positive length, exact absolute ordered offset,
canonical base64, matching SHA and **byte-for-byte equality** to corresponding
slice of the explicit source. Prefix and suffix total bytes and SHA recompute
against explicitly supplied source, no missing/overlap/reorder. Actual B
independently validates complete request again. A valid resume for a different
source, even if same length and line counts, is refused. Caller can change
the entire authoritative source plus all pins to get another self-consistent
result; not evidence of external authenticity.

Actual exact monolithic root.quarantine(raw) once per audit. Independently
split on physical LF, include CR before LF in bytes/hash, preserve nonempty
final unterminated line, no phantom terminal blank line. Exact lengths,
offsets, ordinals and SHA checked against complete actual accepted/rejected
line projections; preserve actual root rejection reason precedence. No
assumption that invalid UTF8 is safely decodable. Actual B.checkpoint(prefix)
and B.resume(request) executed for every seam; independent complete prefix
checkpoint derived from authoritative raw bytes and committed common
inventory. Compare every exact primitive and type with caller and actual B
checkpoint, plus exact complete actual B audit and receipt SHA with root/
physical oracle. Result contains common full ordered inventory once (line,
offset,length,sha,status,optional rejection reason,terminated_by_lf), common
stream audit SHA, and per-seam prefix/suffix/checkpoint/resume SHAs.
No raw byte source, base64, decoded record or private values emitted. Digests
may still leak guessable content; synthetic inputs only. Common stream audit
SHA binds B's original inventory (no extra terminated flag); separately
line_inventory_sha256 binds result inventory with terminated flag.

Committed prefix lines are exactly those terminated with LF at cursor;
completed byte end (inclusive physical LF, exclusive byte offset end),
completed line count/accepted/rejected and canonical original complete
receipt list SHA checked independently. Pending length/hash and bounded
buffer length (0 above original 64KiB line cap), overlimit flag verified.
Pending ordinal is completed+1 if any pending bytes, null otherwise. Pending
line status is NOT classified at prefix; pending_line_final_status/reason
refers to actual complete-source inventory after final resume only.
Cursor equal source end can still have pending unterminated final line until
finish; pending_at_source_end explicit. remaining_final_line_count includes
the pending line if any. split_crlf marks bytes straddling CR and LF.
next_byte_is_utf8_continuation only identifies byte class 0x80..0xbf; does not
prove a valid UTF8 sequence. No serialized SHA continuation state, no claim
actual interruption/resume occurred outside synthetic supplied replay.

Bounds intentionally narrower than B 16MiB/20k-line independent larger
domain: root common domain source <=2MiB, max 10,000 physical lines, original
line/record/lexical limits and rejection precedence. 1..4 distinct seams,
each combined prefix+suffix ≤1024 nonempty chunks, chunk ≤1MiB. Outer
raw/canonical JSON <=16MiB including repeated caller-provided base64 plus
source, output <=8MiB including final LF. Source loaded as one bounded
authoritative byte buffer and monolithic root parsed accepted records in
memory for parity; not a streaming memory/performance claim. Strict UTF8 and
JSON duplicate keys, no decimal/exponent/-0 metadata, exact integer types,
malformed/forged checkpoint, source/chunk/digest/cap mismatch fail closed
sanitized stderr exit2, no partial output; valid diagnostic exit0 only.

All three exact literal dependency size/SHA preflight before activation:
compile held B and original root bytes in fixed isolated identities; B's own
reviewed same-byte activation gate checks stream+root and explicit local
import closure. No unknown modules, pyc, arbitrary source path or generic
execution. API rechecks disk pins. Trusted interpreter/stdlib/entrypoint
required; not a sandbox for hostile runtime or concurrent filesystem tamper.

From exact fresh extraction root:
```sh
sha256sum -c portable_lattice/l16/checkpoint-consensus/SHA256SUMS
python -B -m unittest -v portable_lattice.l16.checkpoint-consensus.test_consensus
python -I -B portable_lattice/l16/checkpoint-consensus/checkpoint_consensus.py < portable_lattice/l16/checkpoint-consensus/example.json | cmp - portable_lattice/l16/checkpoint-consensus/example.expected.json
```
Actual fixture 39 bytes, five lines, 2 accepted/3 rejected (blank, duplicate
key, invalid UTF8), seams 0,10 (UTF8 byte seam),14 (CR/LF),39 (EOF
unterminated). Completed counts 0/0/0/4; pending bytes 0/10/14/7; final
unterminated accepted line. 8 methods, 40 exhaustive byte seams grouped
in sets of up to four and 65 independent seeded source/seam physical
oracles, actual B CLI at four seams and monolithic original root CLI,
same-size/count valid alternate-source rejection, stale/deformed/duplicate
seams, empty/terminal LF/CRLF/UTF8, pending 65535/65536/65537 byte transition
including overlong line, exact 2MiB/+1 and 10k/+1 physical line and 16MiB
wire/+1 actual CLI bounds, three pin marker/missing refusal controls.
No extra unique credit for replaying previous B or A tests.

Claim #1 8255441581, #83 exact parent
3f6933e6023085e312719666edcd673790035582; main observed
0bcc074ff0f2324b7a62b0a78949816978a2679d. Source-only, no native/main
integration, persistent storage, provider, external writes, merge or deploy.
