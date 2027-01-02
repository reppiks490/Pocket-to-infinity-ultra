# L05-B · Two-observation revision-sequence continuity audit

Original fixed offline comparison of two explicitly observed immutable-sequence declaration snapshots. Runs exact reviewed L05 independently on each snapshot, then compares distinct event identities across them without claiming historical truth, authenticity, deletion, completeness or hidden/late source behavior. Distinct from unordered L02 replay and E06 qualification. Synthetic rows only, no provider path access, model, network, registry or arbitrary dispatch.

From standalone source ZIP root (Python 3.9+ standard library):

```sh
python3 -B -m portable_lattice.l05.continuity.continuity < portable_lattice/l05/continuity/example.json
python3 -B -m unittest -v portable_lattice.l05.continuity.test_continuity
```

API `continuity.audit(before,after,before_windows,after_windows)`; exact JSON envelope. Both event arrays use L05 entity_id, sequence positive integer ≤2^53−1, revision_id, lowercase payload_sha256. Both inclusive explicit window arrays use entity_id,start,end, unique per snapshot; omitted windows, out-of-window event, malformed/duplicate JSON field, numeric real, oversized or unsupported input rejected (4 MiB UTF-8 CLI input, 32 MiB output, L05 max 10,000 events and 10,000 windows per side; original identifier limits apply). Fixed sanitized stderr JSON, exit2 and no partial stdout for malformed input. Valid diagnostics report exit0, including conflicting observations.

Independent exact L05 audits expose original gap ranges, conflicts, repeats and reversions inside each snapshot, without bridging gaps or conflicts. Cross-snapshot comparison uses exact typed tuple (entity_id, sequence, revision_id, payload_sha256), sorted literally. Distinct identities partition:

- retained (present on both sides)
- missing_in_overlap (prior identity no longer observed although its sequence lies inside explicit later window for its entity)
- outside_later_window (prior identity unavailable for comparison because either its entity has no declared later window or its sequence is out of that window)
- prior_gap_newly_observed (new identity in prior declared window at a coordinate with no prior event)
- newer_extension (new identity beyond prior end)
- earlier_extension (new identity below prior start)
- newly_declared_entity (no prior declared window)
- new_variant_at_prior_coordinate (different new identity at a prior occupied coordinate, not a newly observed gap and never silently paired as an update)

The first three classes partition prior distinct observations; retained plus the five new classes partition later distinct observations. Coordinate conflicts and global revision-ID conflicts list both exact distinct claim sets where both snapshots contain respective coordinate/ID and their union has multiple distinct identities; these diagnostics may overlap the above partitions, and persist if conflicting sets were already present in both snapshots. L05's per-snapshot conflict evidence remains independently visible.

Duplicate receipt counts are kept separately as extra copies max(0,count−1), including changes when identities appear/disappear; distinct presence is never inferred from count delta. Output stage hashes bind normalized input arrays (sorted by canonical ASCII JSON, preserving duplicates) and each original audit output; categories digest is separate; transport SHA binds exact raw request. Full original per-snapshot counts, compact gaps (never enumerate numeric ranges), and cross-snapshot witnesses are returned. Missing prior observations are not proof an event was deleted, and filling a prior gap is observation evidence only. Newer sequence extension does not prove real-world chronological arrival. All timestamps/physical provenance are outside scope.

Fixture: prior entity sequence 1 outside later window, seq2 retained with one fewer duplicate extra, prior seq3 absent in overlap but new conflicting same-coordinate/revision variant, prior gap seq4 newly observed, seq6 newer extension, separate new entity. Exact L05 original ZIP SHA b0d262883b42c8e843c1a9da3b4ea2097eafe282812c7241a1acef046c5f2c09; vendored unchanged original source hash d5816edccc7fc71006387f957174c8565157c07d0adf86ade8ae879f996711e5. Main b5a2ec877391b710e84a3487b6f91e3673b2d107, #111 parent 1d3442ae94e37efe9be78b335faadaa843b4446e, claim 8244672556.
