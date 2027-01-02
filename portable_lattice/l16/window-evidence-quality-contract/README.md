# L16-L — per-band custody evidence quality contract
A fixed offline quality consumer of actual L16-J multi-window seam custody. A global covered-byte count does not say whether a particular review range meets a caller's independently declared withheld/gap/rejection limits. The new contract never opens or recovers an archive, infers classification of hidden bytes, claims source authenticity or external completeness, chooses a policy, or borrows receipt evidence across partitions. The original J and its dependency closure are unchanged.

    python3 -I -B portable_lattice/l16/window-evidence-quality-contract/window_quality.py < portable_lattice/l16/window-evidence-quality-contract/known-rejected.json

Input exactly `window_request` (unmodified L16-J envelope), `window_receipt_sha256` (actual canonical sorted compact ASCII J receipt excluding final LF), and `bands` (1–8 positive ordered disjoint half-open review intervals that exactly tile the supplied expected range, never reordered or filled). Each band has exactly `start_offset`, `end_offset_exclusive`, `max_withheld_bytes`, `max_undeclared_gap_bytes`, and `max_rejected_bytes`. All bounds are explicit integers in [0,2097152]; caps may exceed band length. Within-window unverified bytes are withheld in this contract, distinct from undeclared gaps; no silently merged category.

Actual original J validates all H/F/E/D proofs, hashes, source and geometry, then the canonical receipt pin and request/root binding are verified. All nine original source length/SHA pins checked before activation, held buffers privately staged and only the literal reviewed J CLI run with isolated Python, reduced environment and fixed timeout. This is source verification, not a hostile-runtime sandbox.

After actual J verifies the supplied selected physical-line metadata and raw proof bytes, independently intersect each selected line span ONLY with its own partition, then with each caller band. The consumer does not read or output raw contents or line IDs. The clipped accepted and clipped rejected byte counts are exact on the supplied qualified coverage; a clipped fragment may be part of a physical line and is not necessarily a full accepted/rejected record. Sort/check disjoint spans and independently reconcile per-window and aggregate J coverage; each band has exact conservation:
`accepted_verified + rejected_verified + within_window_unverified + undeclared_gap = band_length`.
Within-window withheld and undeclared gap caps get exact pass/fail against these counts. Rejection lower bound equals verified clipped rejected bytes. The conservative upper adds **all** unknown bytes (both withheld and gaps). It is NOT claimed sharp; unknown bytes may be constrained by undisclosed physical-line geometry or header counts, neither inferred nor reconstructed. Rejection status is:
- `violated` only if lower exceeds caller cap;
- `satisfied_conservative_upper` if upper <= cap, irrespective of unknown classification;
- `withheld_unknown` otherwise. It is not a failure or a passing observation.

Overall qualification: violation if any direct cap is violated; otherwise withheld if any rejection bound straddles a cap; otherwise satisfied on supplied evidence. No external or full-source assurance. Both request canonical SHA and actual J receipt SHA bind the output; do not establish authorship. Band ordinals zero-based, exact supplied bounds and anonymous counts only; no raw content, line IDs, raw hashes, assignments or actual recovery.

## Falsifier
Same 9-byte synthetic root with accepted first/last and rejected middle physical lines. Actual two different J views each cover6 and withhold3. Middle-band cap0: if actual rejected line is verified, lower3 violates. If middle line withheld instead, lower0/upper3 gives withheld_unknown, **not** a claimed pass. Another actual view omits middle window outright: gap3 differs from within-window withheld3. The gap-vs-withheld method additionally executes a real J view with a declared partition disclosure=null, and separately compares the same absent byte interval outside a declared window using an independent dense per-byte oracle. Further fixtures explicitly clip a partial rejected line, and fully covered known rejection exactly at cap qualifies. Direct small dense byte-position oracle independently compares accepted/rejected/withheld/gap across five generated geometries; eight-band cap and all nine exact source marker refusals checked. Synthetic only.

Bounds: actual J source<=2MiB, 2–4 windows, 1–4 partitions per window, ≤1024 verified fragments; 1–8 bands; original J canonical input<=32MiB+8192, outer canonical/raw<=that+4096; J stdout<=1MiB; output<=256KiB. No truncation. Strict JSON duplicates, noninteger numeric lexical values, malformed layout, stale pins or invalid proof refuse exit2 with no stdout. Two-level receipt qualification is unchanged. No live/provider/network, install, registry, native route, deployment or data mutation.

    python3 -I -B portable_lattice/l16/window-evidence-quality-contract/test_quality.py

Source closure and exact fixed synthetic fixture pins are indexed. Prior upstream methods not counted as new.
