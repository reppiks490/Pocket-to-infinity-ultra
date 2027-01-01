# L05-V4-K: dual revision-window / physical custody clip binding

Fixed synthetic cross-family source composition, not new provenance,
source authenticity, whole-line binding or reconstruction. Actual L05-J
audits two separately pinned detached revision window commitments and
their selected common payload bytes; actual L16-J audits two ordered
disjoint same-root custody windows with each own H/F/E/D clipped proof
evidence. This tool asks a narrower question on explicit caller mappings:
how many independently verified **own window clip bytes** agree with
the actual selected payload bytes from its corresponding revision
window? L05-I binds whole selected G payloads to selected D physical
lines, L16-I checks one window's nominated seam sides with actual I;
neither compares two distinct revision windows and two distinct own
custody windows. No guessed mapping from equal content or hashes,
automatic selection, inferred identity/history/immutability, actual
archive data, retention edits, hidden recovery, or source truth.

Input exact {coherence_request,coherence_stdout_sha256,custody_request,
custody_stdout_sha256,expected_root,nominations}. Exact original J and W
requests and canonical compact sorted ASCII stdout SHA256 INCLUDING LF.
Two custody windows exactly, earlier/later order as supplied, same
explicit caller root. Actual J and W fixed CLIs both recomputed and
verified; J actual dual G, W actual H/F/E/D with original nested pins.
All twelve exact source buffers preflight, private tree same checked
bytes staged, fixed J/W -I -B reduced environment deadlines150s each;
F fixed reviewed module held buffer compile inside private tree to
requalify present own partition receipts. No public/remote
dependencies, caller-selected entrypoint, installs, registry or
activation; trusted OS, Python, stdlib and workspace parents, not
hostile-runtime sandbox.

1..16 explicit one-to-one nominations of distinct sequence and physical
line ordinal {sequence,line,start_offset,length}. Sequence must be
ACTUALLY selected in both G windows; no common selection inferred from
metadata or another sequence with equal bytes. Caller geometry disjoint,
positive length<=64KiB within actual supplied root header bounds; actual
provided line geometry must exactly match when disclosed anywhere;
cannot overlap another supplied ordinal. If no supplied physical proof
for that ordinal, caller geometry remains unverified, no byte assertion.
Line identifier, sequence, raw content, raw receipt data never emitted.
Exact nominated payload bytes decoded only from actual G selected
payloads, size/hash rechecked and full common selected equality counts
crosschecked actual J. Metadata status, actual common-byte equality
summary and custody inter-window status remain separate.

Requalify each present own H partition's F receipt, exact root/header,
selected raw length/hash/canonical base64, direct raw clip intersection
against F actual range_data pieces and W actual per-window coverage.
Never select a whole-line disclosure from another partition/window to
fill own clip. A whole raw line may be disclosed by the other partition,
yet absent in this window's owned byte coverage. For each nomination
and side, expected scope is intersection of caller declared line
geometry with that side's actual custody window target. Distinguish
outside, fully missing, partial, complete clip equal/different/length
incompatible. Actual selected payload length must equal declared
physical line length for local byte-offset correspondence; otherwise
present clip is counted length-incompatible, not a fabricated comparison.
Compare only local offsets of independently confirmed own clips to
that same-side actual selected payload. Enforce byte conservation
covered+missing=declared clip, equal+different+length-incompatible=covered.
Complete clip is NOT whole line; no union of windows, no whole-line
equality verification even if chosen clips together cover all bytes.
Missing clip remains withheld even if a different receipt supplies
full raw bytes; missing never counts as mismatch or equality.

Falsifier actual physical line {} LF, earlier G {x LF and later G x} LF
have different full supplied payloads, both independently own clips
equal ([0,1) and [1,3)); J different selected full bytes and W own clip
match do not imply full equality. Missing own left clip remains missing
despite right physical proof disclosing whole nominal line. Partial
left mismatch and independent right selected length incompatibility,
outside/contradicted geometry, no borrowed bytes, unverified geometry
and actual 16 nominations. Eight direct seeded byte-position controls,
12 valid-input marker pin refusals, stale digest/root/sequence, duplicate
nomination/Boolean ordinal and duplicate key refusal. Eight new methods,
four exact CLI fixtures; no repeated upstream test credit. Initial red
missing entrypoint; an initial deliberately invalid H all-missing
window fixture refused (H requires at least a verified header); corrected
fixture has another independently known physical line, no nominated
own-clip bytes. No production behavior was altered for this correction.

Bounds own input raw/canonical<=48MiB+16384, J<=16MiB+4096,
W<=32MiB+8192, original G<=8MiB/2048 rows/64 selections, L16<=2MiB
source/4 partitions each/64 selected lines per E. Output<=8192 bytes;
strict UTF8, duplicate keys, bounded integer metadata, floats/nonfinite/
negative-zero refuse, static exit2 stderr and no stdout on invalid.
Anonymous counts, reproducibility digests not privacy guarantee;
synthetic non-sensitive only. No actual archives, source authority,
hidden bytes, credentials, external providers, broker, spending,
arbitrary dispatch, native, deployment or merge.

Exact L05-J #111 1b199c9185206d1548e836d9db90707a39d3093f source ZIP
24497B SHA 16476192f5e61eae84272fc768d92bc345c8a35b0dce682a6e11dde04c69fac2;
L16-J #83 5dcdb556af17d64d2c27f2475dfe4f87fc5c7422 source ZIP 49755B
SHA cd603a7cde4933b645f0f888181af2f8ed4bc5912813b68b11e8fcc8edd6f8c6.
Exact already verified remote ZIP copies, 12 reviewed original runtime
files embedded unchanged only, no loose dependency edits. Own #111
local preregistered candidate pending review, no claim or public write.
Observed main0359cc67963d70792794bb57d6944eaaf76f3589 and #244
974a16d00b3cae1427cc41becdf68536007853d6; no adoption claim.

Replay from extraction root:
    P=portable_lattice/l05/dual-window-custody-binding
    sha256sum -c "$P/SHA256SUMS"
    python -B "$P/test_dual.py"
    for n in different-full-same-clips missing-own-clip partial-and-length-mismatch known-outside; do
      python -I -B "$P/dual_binding.py" < "$P/$n.json" | cmp - "$P/$n.expected.json"
    done
