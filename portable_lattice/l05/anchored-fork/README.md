# L05-V3-B — two supplied anchored chain comparisons

Fixed offline comparison of two exact supplied payload-bound chains for the
same literal entity and identical declared anchor sequence and digest. No
external retrieval, chronology, ownership, deletion, authenticity, identity
or actor inference. Same-anchor recomputed alternate suffixes can both pass
internal consistency; this tool exposes their divergence, never selects a
winner or infers tampering by an external actor.

Input exact left, right (each original L05-A chain request) and receipt_sha256
mapping exactly left/right to SHA256 of each full original L05-A canonical
receipt, ASCII sorted compact JSON without trailing LF. Recompute both actual
reviewed A receipts, exact digest match. Same literal entity ID, exact same
anchor sequence+digest; differing anchors or entities refuse, even if suffix
events happen to look alike. Different expected ends allowed.

Independently recompute each declared event's payload SHA256 and framed entry
SHA256 using struct.pack over literal UTF8 identity, uint64 sequence, actual
payload length, raw SHA256 and previous digest. Identify global revision-ID
conflicts and duplicate coordinates from supplied declarations; independent
consecutive anchored prefix and first break must exactly match actual A
receipt. Never iterate declared sequence gaps or bridge gaps, invalid events,
wrong links. Reordered input accepted if declared coordinates agree.

Longest common **anchored** prefix is digest and exact canonical entry-byte
equality across the two independently verified contiguous prefixes. A shared
anchor with zero subsequent common anchored rows is reported as count0,
null start/end and last digest equal to anchor. Identical means the *declared
chains relative to this anchor* are complete and equal; empty windows are
allowed and no observed row implied. Exact extension means both complete,
all shorter anchored entries equal, longer continues; neither shorter view
nor missing data implies deletion. Anchored fork requires both complete and
first anchored digest divergence at same coordinate; equal payload hashes
can diverge if framed revision identity differs. Any broken declared window
sets classification unqualified even if both observed prefixes agree or
diverge before the break. Such a bounded first anchored divergence remains
visible, not a qualified full-window fork. No later unanchored spans promoted.

Output only canonical input/receipt/entity digests, supplied anchor,
sequence/count summaries, common anchored prefix and first anchored
divergence digests; no entity or revision ID echo, raw payload, raw entries,
or inferred history. First break diagnostic reasons and coordinate are
from actual A, independently checked. Hashes can be sensitive; synthetic
only. Caller anchor and supplied digests do not prove identity, authenticity,
immutability, completeness, deletion, or actual historical truth.

Bounds: raw and canonical pair JSON ≤4MiB, 256 rows each side, shared
aggregate decoded payload bytes ≤2MiB, exact A per-payload cap64KiB and
portable positive event sequence ≤2^53−1 (anchor may zero), original A
strict identity, canonical base64, duplicate/float/negative-zero refusals,
1MiB canonical output. Malformed input/receipt/context/pin/overlimit refusal
exit2 sanitized stderr no stdout. Well-formed chain diagnostics including
gap/invalid/unqualified exit0, not passing history certification.

Both literal immutable source files preflight length and SHA before loading
A root from held exact same bytes; A's existing fixed original loader
independently verifies and compiles its own sibling exact bytes. No arbitrary
input path/module/code/cache, recommend isolated fresh CLI -I -B; not sandbox
for hostile interpreter or stdlib.

Claim #1 8253885252, PR #111 exact parent
362f18120f10355394c4703ba0093be683f2c357, observed main
9bfa15b5c3aabdf958b511450f5e258c3fde8f4c. SOURCE_PINS.json records exact
remote Git blobs/source SHA and commit. Untouched source dependencies in
standalone ZIP only; no loose dependency overwrite.
17 actual methods, 30 seeded independently framed complete fork/extension/
identity controls, exact two CLI fixtures (complete same-anchor divergent
fork and unqualified gap). Test-first missing CLI observed; no semantic-red
claim for initial missing code. Recomputed alternate suffix, gap no bridge,
earlier divergence before later break, wrong anchor link, duplicate coordinate,
global revision conflict, equal bytes/different framed revision identity,
zero/empty prefix, order, extreme sequence, exact raw 4MiB/+1, exact 2MiB
aggregate/+1 and 256/257 rows, 64KiB payload/+1 and canonical base64 refusal,
benign altered source marker never executed. No extra credit for repeated
actual A calls or generated controls.

From fresh extraction:
  sha256sum -c portable_lattice/l05/anchored-fork/SHA256SUMS
  python3 -B portable_lattice/l05/anchored-fork/test_fork.py
  python3 -I -B portable_lattice/l05/anchored-fork/anchored_fork.py < portable_lattice/l05/anchored-fork/example.json | cmp - portable_lattice/l05/anchored-fork/example.expected.json
  python3 -I -B portable_lattice/l05/anchored-fork/anchored_fork.py < portable_lattice/l05/anchored-fork/example.gap.json | cmp - portable_lattice/l05/anchored-fork/example.gap.expected.json
No registry, native route, external write or deployment.
