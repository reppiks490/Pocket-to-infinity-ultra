# L20-V3-B2 — caller-choice feasibility, typed mass and declared chain effect

Fixed synthetic offline consumer of actual L02-V3-C/B, L08-V3-B and L07-V3-B.
Distinct from original slice B's conservative conflict-withholding preview: a caller
explicitly nominates *every* conflict group's whole-side choice, binds exact receipts/
snapshots, and the chosen result—not some feasible alternative—is checked against
declared constraints, forward crosswalk mass and fixed child-to-terminal reachability.
No autochoice, actual merge/join/cascade/mutation, inferred identity/inverse, business
decision, authorization, source truth or all-19/joint acceptance claim.

Input exactly resolution, constraints, mapping, source_bounds, children, parents.
Resolution is original L02-B exact envelope: base,left,right,key_fields (fixed
["bridge_id"]), snapshot_sha256 (typed multiset per side), receipt_sha256 (exact
L02-A preview), choices (each key_sha256, group_sha256, choice base/left/right).
Snapshots are bridge rows, exactly bridge_id (not null), source_category (nonnull),
optional tag scalar only. Every supplied branch row must be valid and category known;
no hidden malformed or unknown unchosen branch values. L02-C constraints are the actual
original bounded row count / field present / nonnull / type count interval declarations.
Use original exact L02-C audit to count feasible whole-group choice combinations and
original actual C.B.resolve on *caller* choices only. C may compute a hypothetical
witness internally; it is neither used nor emitted as a choice. Only actual caller
decision receipt/digest, exact merged multiset hash and replay proofs plus independently
measured chosen constraint values emitted. If no feasible combination or explicitly
chosen combination violates the constraints, refuse entire output—even when another
alternative is feasible. Caller must generate/provide the exact prior L02-A receipt
and per-side multiset digests and group hashes from reviewed original producer; no
automatic selection or unbound choices.

Mapping uses exact L08-B explicit selected-version "many_to_one" contract. All edges
selected version only, fully covered typed source/target domains, one unique forward
target per source, refusal of ambiguous/unknown/duplicate edges, no inverse or selected
source inference. Signed negative zero in category refuses because old L08 merges its
identity, while L02/L07 preserve signed-zero distinctions in the bridge/child identity
fields. Bool/int/real/string category identity remains distinct. Project before
base and exact caller-resolved bridge rows by preserving all supplied fields and deriving
only terminal_key from the explicit selected forward mapping. No payload join.
Independently compute typed source and target row counts, include zero-mass vocabulary
members, check conservation and pass actual target totals + same caller-declared explicit
source_bounds to actual L08-B for each snapshot. Check actual source masses fall inside
both declared and L08-B attainable intervals; even if another distribution is
globally feasible, the actual caller-choice distribution must comply. L08-B mathematical
witnesses are hypothetical, never used to invert or alter supplied bridge rows.

Fixed child rows exactly child_id (nonnull explicit unique identity), optional bridge_ref
(missing/null status preserved). Terminal parent rows exactly terminal_key (explicit
target-vocabulary category), terminal_id (nonnull explicit identity). Parents exactly
the same supplied records on both sides and children exactly the same rows; actual L07-B
chain impact consumes base/choice-projected bridge tables with fixed child_id/terminal_id
identity keys and child.bridge_ref→bridge.bridge_id→bridge.terminal_key→parent.terminal_key.
Unique bridge/terminal only; duplicate bridge ambiguity, missing/orphan/null or ambiguous
terminal recorded, no guessing. Duplicate terminal identity status and no identity change
claim when unavailable. Independent nested-loop typed path verification on both sides,
pointer/terminal identity checks and exact input digest. Parent/path effects genuinely
follow supplied caller changes instead of independent unrelated receipts.

Bounds: up to 64 bridge rows per supplied snapshot and chosen result, 64 children and
parents each, at most four conflict groups, up to eight source/target categories, inherited
L02-C consequence and field/byte bounds, safe scalar integer range, finite binary64,
512 KiB raw input, 4 MiB output. Strict JSON duplicate keys and malformed/ambiguous
requests fail closed with static error, exit2 and no partial stdout. Bounded UTF-8 strings
and typed domain, no arbitrary caller code/path. Preflight all ten exact reviewed source
members with literal size/SHA before activating any, compile exact held outer buffers;
original C nested B/A, L07-B nested A/FK and L08-B root loaders themselves use fixed same-byte
verification, no pyc/path lookup. Trusted entrypoint/interpreter/stdlib/OS required, not sandbox.

Exact fixture: base bridges b1:A,b2:A,b3:C; left edits b1:B, duplicates b2:A/C, b3:A;
right edits b1:C,b2:B, b3 unchanged. Explicit two left choices, exact original
receipt hashes. Constraint row_count=4: three of nine whole-group combinations feasible;
caller chooses four rows. Source A,C map T1, B maps T2; before target mass T1=3 T2=0,
after T1=3 T2=1. Child x reaches P1→P2 (changed), y becomes ambiguous duplicate bridge,
z reaches same terminal despite bridge category change, w orphan remains orphan. Alternative
caller choice b1:right gives same terminal because A/C both map T1, not guessed inverse.
Alternative b2:right violates row_count even though other choices feasible; fail closed.

19 actual test methods / one exact CLI fixture; second static typed-category synthetic
test input independently bound by exact L02-A fixture producer at build (int 1, bool true,
real 1.0 distinct). Independent fixture group counter, direct source/target mass count
and nested-loop typed path/terminal identity oracle, caller choice feasibility counterexample,
wrong receipt/group/choice, invalid mapping/signed-zero/unknown, impossibility of actual
source mass, duplicate stable child, terminal ambiguity/orphan, caps, input binding,
changed dependency and disposable benign timestamp-valid cache marker. Four representative
red tests before CLI existed, final green; no full-project TDD claim. Fixed source capsule:
  sha256sum -c portable_lattice/l20/compositional-acceptance-v1/slice-b2/SHA256SUMS
  python3 -B portable_lattice/l20/compositional-acceptance-v1/slice-b2/test_slice_b2.py
  python3 -I -B portable_lattice/l20/compositional-acceptance-v1/slice-b2/slice_b2.py < portable_lattice/l20/compositional-acceptance-v1/slice-b2/example.json

SOURCE_PINS lists exact immutable #85 C archive (includes B/A), #123 chain-impact and
#122 reverse-mass archive identities. Only own slice-b2 files and source ZIP proposed;
embedded exact dependency copies, no loose original overwrites, registry/native/merge/deploy.
