# L07-V3-D — candidate identity incidence changes, not path resolution

Fixed offline synthetic consumer of actual L07-V3-C ambiguity explanation,
which recomputes B and its A receipts for the same supplied child rows in
both snapshots. C explains all candidate paths snapshot by snapshot; D
compares the exact typed declared identities and edge incidences between
those snapshots even when C's nominal classification and actual blocked
status remain unchanged. Distinct from B's actual reached terminal impact.

Input exactly {"explanation": C request, "explanation_sha256": SHA256 of
actual C report canonical ASCII sorted compact JSON (without LF)}. D
recomputes actual C and checks the supplied digest, including actual B/A
receipts bound by C; no external report/ledger accepted. Child IDs are
already validated complete and unique by B. Only ambiguous first-hop
children in at least one snapshot are within scope; compare only when
ambiguous on BOTH sides, every candidate bridge and terminal identity is
complete and globally unique in the entire declared respective snapshot,
and each bridge path has at least one terminal candidate. Otherwise withhold
all three deltas for that child, with reasons. A second-hop ambiguous
lookup CAN have multiple separately globally unique terminal IDs; C's
classification then remains unresolved while D can compare all candidate
edge incidences, NOT resolve one path. If a bridge path lacks any terminal
candidate, D withholds (not an inferred disappearing terminal). Children
ambiguous on neither side are counted outside scope. When one side is
outside the ambiguity scope, no actual status is claimed for that side.

Use exact full typed tuples from C's validated original key domain for
set identity: bool/int/float/string distinct, signed zero distinct,
literal strings, composite key field order. Reconfirm per-candidate
identity state and digest against C's exact candidate ordinal receipt.
Relocation/reordering of source rows cannot change identity incidence.
Compare bridge and terminal identity sets independently and exact edges
(bridge identity,terminal identity), report retained/added/removed counts
and digest witnesses for each. Each before/after count conserved; terminal
set counts differ from edge incidence counts if multiple bridges share
the same terminal. No raw rows or key tuples, no chosen path, no joins,
no mutation/cascade or source authenticity. Digests can disclose information
by guessing and are not privacy; synthetic labels only.

Exact example: child A convergent_unique both sides, B1/B2 replaced by
B2/B3 with same terminal; bridge and edge sets each retain 1/add1/remove1.
Child B divergent_unique both sides, bridge/terminal sets unchanged, two
edges removed and two added. Child C blocked with orphan candidate path,
all comparison withheld. No actual terminal becomes available.

Inherited actual B/A/FK bounded scalar/row/field limits, C input 1MiB,
output 4MiB/4096 bridge and 8192 terminal candidate incidences across
both sides. D raw and canonical request <=1MiB, output <=4MiB, fail
sanitized stderr exit2, no partial stdout. Same-byte exact literal C/B/A/FK
source pins verified before activating held C bytes (C independently
verifies held B; B/A verify next exact source); benign tampered dependency
marker refused before activation. Trusted runtime/site filesystem and
stdlib required, no hostile environment defense or concurrent tamper claim.
Not native/spreadsheet/registry/deployment, no external action.

Replay from fresh ZIP:
```sh
sha256sum -c portable_lattice/l07/candidate-delta/SHA256SUMS
python -B portable_lattice/l07/candidate-delta/test_candidate_delta.py
python -I -B portable_lattice/l07/candidate-delta/candidate_delta.py < portable_lattice/l07/candidate-delta/example.json | cmp - portable_lattice/l07/candidate-delta/example.expected.json
python -B -m unittest -v portable_lattice.l07.ambiguity-explanation.test_ambiguity
python -I -B portable_lattice/l07/ambiguity-explanation/ambiguity_explanation.py < portable_lattice/l07/ambiguity-explanation/example.json | cmp - portable_lattice/l07/ambiguity-explanation/example.expected.json
```
11 new methods, 100 independent seeded direct candidate edge set oracles,
typed and row permutation controls, wrong identities/receipt/transport,
candidate cap and four benign dependency markers; 1 fixed exact new CLI
fixture. Repeated upstream C 8 methods/1 fixture separately. C direct
script path import initially failed; documented module invocation passed.
Claim #1 8255920352; exact #123 parent 866c774059f1b563727045dec747ccf97dcee852.
