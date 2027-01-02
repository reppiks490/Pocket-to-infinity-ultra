# L20-B — fixed supplemental acceptance archive

Six **original byte-identical** source ZIPs downloaded from their immutable
GitHub publication references, compared to the original local ZIPs and pinned
SHA-256 before packaging. Exact commit heads, PR numbers, original archive
sizes and member inventories are in MANIFEST.json. This supplement does not
include, replace, or modify original L20 (#150, SHA-256
795ad8e306314420bcdf122aa1f988ca008cf1360b34a767742daad5c772ba4f).

From this directory (Python 3.10+, standard library, synthetic fixture only):

```sh
python3 -I -B verify_supplement.py
python3 -B -m unittest -v test_followup
python3 -I -B verify_supplement.py | cmp - replay.expected.json
sha256sum -c SHA256SUMS
```

The verifier accepts no arguments or manifest-supplied commands. A literal
source index and six reviewed entrypoint pairs are compiled in the verifier.
It compares the supplied index to that fixed index and checks the complete
archive directory inventory. First preflight **all six** exact SHA-256,
sizes, CRCs, member names/types and bounded expanded sizes before execution.
Reject symlinks, duplicate/case-fold collisions, suspicious paths,
absolute/traversal paths, encrypted entries, unknown members, missing or
extra nested archives. Validate again on the same in-memory bytes before
writing regular files only to unique private temporary directories. Run
the literal unittest module and CLI fixture for each verified archive
under that isolated working directory; compare CLI stdout exact bytes to
the preserved expectation. No user-supplied fixtures, arbitrary command
dispatch, network access, dependency installation, provider execution,
model training, deployment, data completeness, or native runtime claim.

Replay counts from execution: E02 11, E03 9, E04 9, E05 6, E06 14,
L15-B 9; **58 component unittest methods and 6 exact CLI matches**.
Four separate verifier regression tests validate real preflight, missing/
tampered/extra/archive index refusal before component run, hostile
member paths/types, and CRC detection even with adjusted archive SHA.
The replay receipt has no wall-clock timing or mutable source authority.
