# L02-V3-B — exact caller-choice resolution preview

Fixed offline companion to L02-V3-A, which withholds all merged rows on
divergent edits. Requires one explicit caller choice from base, left, right
for every conflicted typed key. Stale, missing, duplicate, unknown, extra or
malformed choices refuse the entire request without partial output.
Nonconflict choices remain unchanged. Preview only; no mutation, inferred
choice, authorization or automatic conflict resolution.

Input exact keys: base, left, right, key_fields (original V3-A schema);
snapshot_sha256 mapping exactly base/left/right to lowercase SHA-256 of
canonical JSON sorted row multisets (duplicates retained, order irrelevant);
receipt_sha256 exact SHA-256 of recomputed full V3-A receipt canonical JSON;
choices list of exact objects {key_sha256,group_sha256,choice}. key_sha256
is the V3-A typed key digest; group_sha256 is SHA-256 of the complete
conflicting V3-A group receipt. Canonical JSON is original L02 UTF-8 sorted
keys compact separators no NaN; digest excludes terminal LF. Sort row objects
by canonical JSON text, not guessed key. No source authenticity from hashes.

Every input validated by actual V3-A; every digest checked; every conflict
decision bound to exact current receipt. Preserve typed-key multiplicity and
duplicates including absent vs null, bool/int/real/text, composite keys and
signed zero. Deletion possible only by explicit choice of empty side group.
Nonconflict selected counts/digests checked against V3-A; total conservation;
actual L02 forward and inverse replay verifies each final endpoint from each
snapshot. No field-level merge, duplicate pairing, row order or chronology.

Limits: raw CLI 4 MiB exactly, output canonical JSON 4 MiB, original L02 1000
rows each side and final result, 1 MiB canonical-row budgets including all
source snapshots, original field/scalar limits, ≤8 ordered key fields. More
restrictive pairwise delta/replay caps cause refusal. Incompatible inputs
return exit 2 sanitized JSON stderr, no stdout. Run Python with -I -B from
fresh exact ZIP. Three literal reviewed source paths are read once, all SHA-256 pins
checked before any activation, and exact verified bytes compiled in memory
in literal dependency order. Inert fixed namespace modules satisfy the
original imports without package initialization, PYTHONPATH resolution,
bytecode cache or another file read. Refuses preloaded conflicting module
identities. Recommended isolated CLI -I -B; not a sandbox for hostile
interpreter, stdlib or general local files.

From extraction root, stdlib only:
  sha256sum -c portable_lattice/l02/resolution-preview/SHA256SUMS
  python3 -B portable_lattice/l02/resolution-preview/test_resolution.py
  python3 -I -B portable_lattice/l02/resolution-preview/resolution_preview.py < portable_lattice/l02/resolution-preview/example.json | cmp - portable_lattice/l02/resolution-preview/example.expected.json

Claim #1 8253199845; #85 exact predecessor
9cf18edd46dc8f9650d10760d41f1f9b434dacde; observed main
2e89624e4866a340f5280d220dfc602ffef7d58e. Exact V3-A archive connector
base64 comparison plus SHA256 ea4e8d0946cb177293e1c22567e4cbb5d7601c633bf5a212e25d6425a3bd86a4,
Git blob a468edd7ad97c5870c6d23969eb02b1970fbe09e. Three unchanged
original modules embedded only for standalone execution; no loose original
overwrite. No native route, registry/MCP, external writes, install or deploy.

19 new methods and one exact CLI fixture; 50 separate seeded independent
typed multiset oracle cases, actual V3-A CLI producer each case. Test-first
positive failed because CLI absent; negative also reached absent CLI (not
semantic red). Final stale snapshot/receipt/group, missing/duplicate/extra,
unknown decision, reorder, delete/modify, composite key, empty/nonconflict,
4 MiB exact/+1, 1000 accepted and >1000 merged refusal, benign altered
dependency marker not executed. Additional adversarial controls verify
caller PYTHONPATH package shadow and unchecked-hash cached bytecode do not
activate; before hardening the specifically authored benign markers did
activate in both controls (recorded loader red). Missing and same-length
changed source both fail preflight. This excludes unknown or arbitrary code. Oracle reconstructs from raw snapshots, not
producer group receipt counts. Repeated runs no additional credit.
