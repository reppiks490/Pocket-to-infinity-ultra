# L20-C — joined-source compatibility acceptance evidence

This is evidence only. It replays the previously authenticated L20 original
ZIP (SHA-256 795ad8e306314420bcdf122aa1f988ca008cf1360b34a767742daad5c772ba4f)
and L20-B supplemental ZIP
(619051d20f1b7eb000e5ce7b5c3ae72f425b484eec9ac409e112eeae0745148c).
The seven exact source ZIPs (one L20 and six nested L20-B originals) are read
from verified archive bytes, never an unstaged working tree. This evidence
archive does not duplicate or modify those source archives.

Pinned reference: reppiks490/Pocket-to-infinity-ultra main
b5a2ec877391b710e84a3487b6f91e3673b2d107; open #150 head
940daed74a4fbd49b7b0081f69174cfbfae42867. MAIN_READBACK.json records
the eight landed L01 exact files fetched and compared by bytes, SHA-256 and
Git blob to original L20. This proves those bytes equal, not that the joined
tree is deployed or merged. No code fetched from main was executed.

All 19 duplicated implementation paths compare byte-for-byte, with no
source overwrite. Four root MANIFEST.json documents (L20, E03, E05, E06)
differ because they inventory different standalone archives. All four
are excluded from the isolated joined root, with exact copies kept in
conflicting-manifests/<source>/MANIFEST.json. No other differing path.
This means standalone frozen-inventory verifier tests must remain separate;
their assumptions intentionally do not hold in a joined tree.

Reproduce with local original ZIPs, Python 3.10+ standard library:
```sh
sha256sum -c SHA256SUMS
python3 -I -B verify_joined.py /path/to/Pocket-Lattice-L20-source.zip /path/to/Pocket-Lattice-L20-B-supplement.zip | cmp - JOINED_RECEIPT.json
```
Only those fixed SHA-256s, nested pins, literal reviewed test modules and
fixture CLI commands can execute. Validate ZIP CRC, regular members and
bounded names/sizes before extraction into a unique temporary tree. The
verifier checks the complete joined file hash map again after replay.
An initial run refused 12 generated Python bytecode cache files; no source
bytes changed. The exact error is retained. The child process environment
was corrected to propagate PYTHONDONTWRITEBYTECODE=1 like original L20,
then all suites reran from a new tree, with strict final file inventory
unchanged. No cache file was ignored or removed from the verification.

Actual successful joined run: 208 exact source/fixture/document members,
26 component suites, 282 component unittest methods and 27 CLI comparisons
(including both L14 fixtures), exact fixture output bytes. L20 standalone
6 verifier methods and L20-B standalone 4 verifier methods are deliberately
not included in joined counts. All synthetic fixtures only. No hosted CI,
live provider coverage, physical installation, production acceptance,
or independent model validity claim.
