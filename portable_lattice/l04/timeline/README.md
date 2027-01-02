# L04-B — fixed-effective known-time visibility timeline

An offline visibility timeline over supplied L04 revisions: hold the
effective-time cutoff fixed and walk changing knowledge time across a
half-open known window. Return maximal contiguous intervals of coherent
selected revision **identities**, including the empty selection before the
first eligible arrival. Audit simultaneous arrivals atomically and
distinguish a newer selected revision from a late older revision that
does not alter selection. No payloads are emitted. All committed inputs
are synthetic.

This is not L05's revision sequence ledger, E01's single historical/observed
comparison or a generic event runner. It uses the exact reviewed L04
point-in-time selector as an independent oracle at every event boundary
and adjacent in-window seconds, plus the two window edges (start and
end-minus-one second). The event-driven implementation independently
updates the candidate state, then compares against the actual pinned L04
selector. A mismatch fails closed. Equal payloads never erase distinct
revision identities.

## Run

From the self-contained source ZIP's extraction root (Python 3.10+
standard library; tested on Python 3.12.16):

```sh
sha256sum -c portable_lattice/l04/timeline/SHA256SUMS
python3 -B -m unittest -v portable_lattice.l04.timeline.test_visibility_timeline
python3 -B -m portable_lattice.l04.timeline.visibility_timeline < portable_lattice/l04/timeline/example.json
python3 -B -m portable_lattice.l04.timeline.visibility_timeline < portable_lattice/l04/timeline/example.json | cmp - portable_lattice/l04/timeline/example.expected.json
```

API `timeline(revisions, effective_at, known_start, known_end)`. CLI reads
strict UTF-8 JSON stdin with exactly those four keys, returns deterministic
sorted compact ASCII JSON plus LF (exit 0), or a static error on stderr
(exit 2) and no partial stdout. It validates exact size/SHA of fixed
L04 sibling source before calling it; this is an integrity check, not
a sandbox or protection from a compromised interpreter/import environment.
No dependency install, network, provider call, writes to inputs, registry
dispatch or deployment.

## Input and output contract

Revisions follow original L04: exact entity_id, revision_id, effective_at,
recorded_at, payload fields; unique revision_id and unique
(entity_id,effective_at,recorded_at) coordinate. IDs are nonblank literal
strings; payload flat portable JSON scalars. All input revisions, including
future-effective/out-of-window, validated by exact L04. Canonical
UTC second timestamps (years 0001–9999, uppercase T/Z only, no offset,
fraction or leap second). End must be >= start. The fixed effective cutoff
and knowledge window are independently supplied; no timestamp assumptions.

- At a known second, select eligible rows satisfying effective_at <= fixed
  effective cutoff AND recorded_at <= that known second. For each entity
  choose max (effective_at,recorded_at), exactly L04's ordering. Not last
  recorded alone. Pre-window eligible records seed the selection.
- intervals: known_start inclusive, known_end exclusive; sorted disjoint
  adjacent, maximal state intervals. Selected identity list sorted by entity,
  includes entity_id, revision_id and both source timestamps, not payload.
  state_sha256 hashes canonical compact ASCII JSON of that identity list.
  Empty selection is explicit. An event at known_start is visible immediately;
  no zero-length provisional interval. The instant known_end is excluded,
  so no revision first recorded at or after end is emitted as an event or
  selected identity. No source identity leakage from future-known rows.
- events: one group per recorded second in the known window, every arrival
  atomically considered before recording resulting identity changes.
  Classification selected = arrival is selected in final state;
  eligible_not_selected = effective-eligible arrival lost to current or
  same-group higher-priority revision; effective_future = arrival known in
  window but effective later than fixed cutoff. A nonselected arrival can
  leave the state unchanged; events still preserved. Selected identity
  changes include prior and new revision IDs per entity, even identical
  payload data; no value comparison or guessed correction semantics.
- counts: input_revisions (including validated excluded rows), in-window
  arrivals, three disjoint classified arrival counts, state-change events.
  All classified counts sum to in-window arrival count.
- oracle_checks: each distinct in-window check second, selected count
  and SHA-256 of oracle-selected identity list; compare exact identity
  state against independent intervals. Include start, end-1, every event
  and each adjacent second when inside window; deduplicate. At a start
  event, if representable, separately compare pre-start seed to L04 at
  start-1 and set start_predecessor_verified=true. Outside-window
  predecessor identity state is not separately disclosed; null when
  not applicable. Zero-width window validates input but has no
  intervals/events/oracle_checks. No control at end is included.
- observation_only=true, source_completeness_verified=false. No source
  availability/provenance assertion, prediction, future state inference,
  payload output, interval deletion or extrapolated chronology.

## Bounds and provenance

CLI envelope ≤1MiB; direct API canonical revision bytes ≤1MiB after
L04 validation. 512 revisions, max 128 in-window arrival groups and
8,192 accumulated interval identity entries, output ≤2MiB. At most
386 distinct in-window L04 check seconds (start/end-1, each group ±1
and exact); plus one optional predecessor and initial complete-batch
validation (start result reused). Work bounded by rows and event/probe
counts, not elapsed window length; no per-second scan of arbitrary spans.
Input numeric values respect original L04 interoperable integer and
finite scalar requirements, duplicate object keys/nonfinite rejected.

Starting main `b5a2ec877391b710e84a3487b6f91e3673b2d107`, issue #1
claim 8244630719. Exact parent L04 #84 head
`c0b8109a26f46ca8b4b22e664341c61ee11f67a5`. Source dependency
bitemporal.py SHA-256
`aee211baa6714029fd29f1aa7c62335d99ccf89831cbafb8b08fec8e9095a3f0`
(5,147 bytes) independently extracted from pinned L20 source SHA-256
`795ad8e306314420bcdf122aa1f988ca008cf1360b34a767742daad5c772ba4f`.
Original code remains unchanged and is included as exact bytes in ZIP
for standalone use. Repo-native use needs this reviewed dependency
present at exact pin. New project-specific implementation; no copied
external implementation/dependency, independent license grant or
route/merge/deployment claim. IDs and timestamps may be sensitive; use
authorized data and share only sanitized evidence. Next: shared integration
lead independently read back source/ZIP and replay tests.
