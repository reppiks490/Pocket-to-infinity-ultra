# Lattice L20-G · direct third-cycle portability qualification

Evidence for the 19 exact reviewed third-cycle extension packs, L01-B through L19-B (L15-C replaces L15-B on this scope), as pinned in L20-E's immutable source index. This is a new runtime matrix, not a repetition of L20-D's earlier original/supplement matrix and not L20-F's joined-tree acceptance.

## Results

Eight direct execution cells: preinstalled CPython 3.12.16 / 3.13.5, Debian GNU/Linux 13 x86_64 Linux, LC_ALL/LANG C / C.UTF-8, TZ UTC / America/Chicago. In every cell, each of the 19 exact source ZIPs was read, checked by original SHA-256/size, exact member set, per-member SHA-256 and CRC, then individually extracted into a fresh private directory. There was no joined tree and no source modification. Tests and fixed CLI fixtures were invoked directly with the requested cell environment; no intervening acceptance wrapper stripped locale or TZ. A real child interpreter probe uses the same interpreter flags and environment as each suite and fixture invocation; its initial/configured locale, UTF-8 mode, UTC/local time and timezone names are recorded. Individual test cases may themselves start subprocesses using their own implementation-defined environment; this is not a claim about every nested subprocess.

| Matrix | Cells | Direct suite runs | Repeated unittest methods | Exact fixture comparisons |
|---|---:|---:|---:|---:|
| CPython 3.12.16 | 4 | 76 | 772 | 88 |
| CPython 3.13.5 | 4 | 76 | 772 | 88 |
| Total | 8 | 152 | 1,544 | 176 |

All passed; the same 193 existing methods and 22 distinct CLI fixtures ran in each cell, not 1,544 distinct tests. No new source test methods are counted. Every fixture output matched its exact preserved expectation and all eight cells shared each fixture digest. No installation, paid service, network, deployment, cross-OS/native-device, source completeness or general portability claim. Evidence only.

## Reproduce or inspect

Source archives are not embedded; use the exact `archives/` directory from the independently SHA-verified L20-E source capsule. The source index contains immutable GitHub commit, PR, path, archive and member SHA-256 pins for the reviewed 19 archives. The run harness accepts a local directory of those exact ZIPs and a new output JSON path, not runtime commands, operation names, user input fixtures or code. It preflights every source against the index pinned in the harness before launching any cell.

On the same preinstalled Linux runtime environment (interpreter locations are literal in run_matrix.py):

```sh
sha256sum -c SHA256SUMS
python3 -I -B verify_evidence.py | cmp - evidence.expected.json
python3 -I -B run_matrix.py /path/to/verified/L20-E/archives new-matrix.json
```

Do not expect byte-identical newly executed matrix JSON because unittest timing/transcript timing, platform release, and runtime metadata can legitimately differ. Independently compare the observed checks and per-fixture SHA-256 values. The evidence verifier checks the archived matrix structure and exact source pins without executing sources; it independently checks all observed test counts, exact output digest, runtime environment probes, fixture counts, cross-cell equivalence and reported totals.

Source provenance: parent-authorized PINNED_INPUTS, exact remote-readback source files independently matched by SHA-256 before relying on the verified identical copies in L20-E. The immutable L20-E source manifest SHA-256 is d6725cac7d5691c542251d31f48d58426a72516495f61a670df48335052b648b. L20-E's previous 23/23 source publication blob identity checks are prior evidence, not counted as new L20-G GitHub readbacks. Base a95d82db1019157b0c17f49c13caba6b03be8b21; prior L20-E PR #150 head f5c98d9e07aa64f9cd0f9f7b05f39b9639532470; claim issue #1 comment 8245042016.

Matrix stdout/stderr hashes record exact actual outputs; test transcripts are retained with any ephemeral cell path replaced by a placeholder. The evidence-only ZIP can be re-opened and its structural receipt independently verified. It contains no deployment activation, private archives, credentials or third-party code.
