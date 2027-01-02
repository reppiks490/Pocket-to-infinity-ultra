# L20-V3-C: cutoff-selected, anchor-bound, declared lineage-qualified interval frontier

One fixed synthetic offline composition of four actual tool families, **L04 → L05 → L17 → L18**.
No all-19 or joint slice A/B/C execution claim. No registry, scheduling, source ownership,
actual availability/chronology, source truth, source completeness, immutability, inference,
external execution or deployment. Caller-supplied anchors are not externally authenticated.

Input exactly surface, effective_at, known_at, chains, before_graph, after_graph, group_id.
The surface uses original L04-V3-A envelope with declared half-open effective/known windows,
flat revision rows and explicit lookup inside both axes. Actual surface generation + lookup
and original pinned point selector must agree with independent exact lexical UTC-second
coordinate selector. Require 2..8 selected source entities. Output includes selected IDs,
actual full surface canonical digest and corner/cell counts, not the full future-visible
surface. The narrow payload schema for each selected row consists of strings:
measurement_id, window_start, window_end, unit, source_id, revision_id, lower, upper,
lineage_input_id, lineage_input_sha256, lineage_step_id. Exact selected entity/source and
revision IDs must match. The selected payload bytes are canonical ASCII JSON with sorted
keys and no spaces; no alternate serialization accepted. Earlier/future rows still validate
in original L04 but are not selected claims.

For each selected entity, exactly one supplied L05 chain must verify complete relative to
its supplied anchor with nonzero anchored prefix; chain entries cap32. Its terminal sequence
must be the selected revision and the exact canonical payload bytes, payload SHA256, and
anchored prefix terminal entry digest must agree. A self-consistent unanchored span, omitted
coordinate, bad claimed link/digest, different selected payload or revision withholds the
entire result. Earlier valid chain entries may be present; no earlier payload content is
emitted. L05 receipt is the exact actual relative-chain audit.

L17 before/after graph delta target list is constructed solely from selected revision dataset
IDs. Both full graphs must pass original L17 audit. For each claim, narrow explicit lineage
binding: raw input dataset declared external in both graphs with digest matching the payload's
lineage_input_sha256; generated selected revision dataset absent in before and newly added
after with exact anchored payload SHA256; producer step absent before, newly added after
with the exact specified sole input and sole output. Input IDs and step IDs must be distinct
across selected sources. Exact typed added edge/node and L17 reverse ancestry paths must
match the declared one-step lineage: input dataset→step→revision dataset. A valid graph
with mismatched digest/producer/input refuses as well as invalid graph. This verifies
consistency of explicit declarations, not file bytes at lineage input, causality, graph
ownership, actual transformation, or ordering of graph snapshots. Extra independently valid
unrelated graph declarations may remain and their metadata can appear in graph receipt.

Only actual byte-bound selected payload's L18 claim fields are passed to exact L18 compatibility
frontier (and original closed-bounds/reconciliation audits). One literal measurement,
window, unit context, unique selected sources and their exact selected revision IDs;
unknown/mixed/ambiguous groups refuse. Independent Fraction all-subsets oracle for <=8
claims checks maximum compatible support and every tied maximum region. No source removed
or truth inferred. Exact fixture three selected claims [0,1], [1,2], [2,3], tied maximum
supports {a,b} at 1 and {b,c} at 2; one later-recorded revision remains unselected.
Six stage receipts (one L04 selection proof, three L05 chains, L17 graph delta, L18
frontier; stage count is derived, not extra methods).
All gate failures emit a static error with exit2 and no partial stdout.

Transport: fixed 512 KiB raw input, exact integer-only JSON numeric tokens for chain
coordinates (measurement bounds text), duplicate keys refused; inherited bounded source
limits and 4 MiB output. 2–8 selected claims, payload strings <=256 UTF-8 bytes plus
inherited L18 field limits. Original four archive refs and nine source members in
SOURCE_PINS. Read all nine exact reviewed files once into bounded preflight buffers,
hash and length verify before activation; outer source modules compile their exact buffers.
L04, L05, L17 use their own same-byte pinned fixed sibling loaders for respective roots.
Original L18 literal imports are bound to exact verified reconcile and bounds modules
in dedicated CLI's fixed private package aliases with empty search paths, not a dynamic
registry; after activate frontier, restore sys.path. No input-selected code/path, no
cache lookup, trusted CLI entrypoint/Python interpreter/stdlib/OS required (not sandbox).

22 actual methods, one fixed CLI fixture, 9 all-subsets interval pair controls plus other
explicit tied/full/disjoint controls. Independent exact chain hash framing test fixture,
independent selection and subset oracle, negative no selection/outside/tie, unanchored
and mismatched bytes/revision, duplicate chain, invalid DAG or wrong digest/producer/input/
changed source, context/source mismatch, multi-entry chain, preflight tamper and disposable
benign timestamp-valid L18 cache marker. Four representative cases executed before CLI
existed (red), final suite green; no full-project TDD claim.

From clean extraction:
  sha256sum -c portable_lattice/l20/compositional-acceptance-v1/slice-c/SHA256SUMS
  python3 -B portable_lattice/l20/compositional-acceptance-v1/slice-c/test_slice_c.py
  python3 -I -B portable_lattice/l20/compositional-acceptance-v1/slice-c/slice_c.py < portable_lattice/l20/compositional-acceptance-v1/slice-c/example.json

Only own slice-c files with exact source ZIP are proposed for publication; dependency members
embedded exact copies, no loose dependency changes or prior acceptance/source-index changes.
