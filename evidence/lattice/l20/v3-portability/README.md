# L20-V3-PORT-01 — five immutable slice top-level CLI portability matrix

Claim #1 comment 8253752445. Five separately published V3 composition source archives A/B/C/D/E, each independently byte-matched to exact immutable GitHub ref and publisher's verified archive. Original source archives intentionally **not embedded** in this evidence ZIP; exact repository paths, Git blobs, commits, publication comments, member lengths/SHA256 and archive digests are in SOURCE_PINS.json. Existing separate source archives remain the executable deliverables. This matrix does not join their domain dataflows or establish product integration, registry, actual provider, Windows/host/browser/device adoption or deployment. No new source method or fixture credit.

## Exact matrix observation

Eight cells: installed Linux Python 3.12.16 and 3.13.5 × LC_ALL/LANG C and C.UTF-8 × TZ UTC and America/Chicago. Independent same-interpreter same-environment direct probe records actual realized locale, Python UTF8 mode, default/filesystem/preferred encodings, isolation, bytecode flag, kernel/arch, January and July 2026 offsets. C had automatic UTF8 mode 1, C.UTF-8 mode 0; both prefer UTF-8, so no ASCII-transport claim. UTC offsets 0/0; Chicago -21600/-18000. Exact original CLI uses -I -B throughout, matching reviewed entrypoints. Slice D invokes internal fixed child processes with its own minimal environment; outer Python executable is inherited, but child locale/TZ propagation is **not** qualified. This is a top-level CLI matrix only.

Seven existing fixed source fixtures per cell: A/B/C one each; D separate and explicitly aligned; E available and threshold-withheld. One extra narrow B conflict-withheld diagnostic and five narrow refusals: direct unframed nested JSONL in A; unknown source category B; incorrect supplied chain anchor C; stale uncertain receipt D; stale retention receipt E. These controls follow existing reviewed test contracts; they are not additional credited fixtures or methods. No test suite is executed by this portability witness.

Actual result: 8/8 cells, 56 exact fixed fixture executions, 8 additional B conflict-withheld diagnostics, 40 narrow refusal outcomes, 104 actual CLI executions in all. Each fixed output matched its exact archived byte fixture; B returned no merged rows/inverse receipt; E withheld fixture itself remains exact; every refusal exit 2 with no stdout and sanctioned static error. All per-case stdout/stderr raw hashes, exits and lengths reproduced exactly across cells. No source file modified. See MATRIX.expected.json for full per-cell environment and exact case receipts; aggregate claims are derived only from those results.

## Reproduce with authorized original source ZIPs

Place the five exact public ZIPs named in SOURCE_PINS.json in a fresh directory called originals (no other files). Use the recorded exact immutable GitHub paths/commits and verify their digests. From the evidence ZIP's extraction root on the same provisioned Linux environment with both already-installed interpreters:

```sh
sha256sum -c evidence/lattice/l20/v3-portability/SHA256SUMS
python -I -B evidence/lattice/l20/v3-portability/verify_matrix.py originals > replay.json
cmp replay.json evidence/lattice/l20/v3-portability/MATRIX.expected.json
```

The verifier pins literal installed Python interpreter paths for this actual environment (no dynamic command selection or install). It accepts only the exact five originals, validates archive length/Git blob/SHA, bounded regular-file paths/duplicate/CRC/member inventories and every checksum before any execution; fresh isolated pack tree per individual case. No archive or manifest-supplied code selection, no generic dispatch, no external access. Approved fixed original CLI only, synthetic stdin, unchanged file hashes checked after each invocation. All outputs preserved as exact digests; original fixture bytes are in the source archives, not recreated. Environment receipt may differ on another provisioned host and should be reported as a distinct result, not edited to force byte equality.
