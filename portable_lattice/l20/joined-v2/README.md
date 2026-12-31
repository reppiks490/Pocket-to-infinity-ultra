# L20-F — joined source v2 compatibility evidence

This is evidence only. It adds all nineteen immutable third-cycle original
source archives to the exact original L20 and L20-B pin from L20-C:
L20 SHA-256 795ad8e306314420bcdf122aa1f988ca008cf1360b34a767742daad5c772ba4f;
L20-B SHA-256 619051d20f1b7eb000e5ce7b5c3ae72f425b484eec9ac409e112eeae0745148c.
The six L20-B nested originals are preserved in that archive unchanged.
Third-cycle IDs, exact archive file names, SHA-256, sizes and publication
PR/head pins are in the verifier's literal THIRD_PINS and receipt.
No source archive is duplicated in this evidence ZIP.

Main readback a95d82db1019157b0c17f49c13caba6b03be8b21,
repo reppiks490/Pocket-to-infinity-ultra; #150 exact head
54e0099bb8841b1a4c8d71ca9a0115272a13a7e8. All eight landed L01 files
match exact Git blob and byte SHA-256 and original L20 bytes. No main code
executed. Parent readback source index supplied hashes only; no commands
from the index are executed. The verifier contains fully literal reviewed
test modules and CLI fixture paths.

Reproduce with local original L20 and L20-B ZIPs and a directory containing
exactly the nineteen pinned third-cycle ZIP names:
```sh
sha256sum -c SHA256SUMS
python3 -I -B verify_joined_v2.py /path/to/Pocket-Lattice-L20-source.zip /path/to/Pocket-Lattice-L20-B-supplement.zip /path/to/exact-third-archives | cmp - JOINED_V2_RECEIPT.json
```

All pinned original ZIPs are checked by exact SHA-256, bounded archive and
member inventory, CRC, path and regular-member safety prior to extraction.
The joined tree uses reviewed exact source and fixture bytes only; every
duplicate implementation path compares byte-for-byte. Root MANIFEST.json
has fourteen distinct original variants inventorying distinct standalone
archives; all are excluded from the joined root, preserved exactly under
conflicting-manifests/<source>/MANIFEST.json, and individually hashed.
No conflicting implementation or fixture paths; no hidden overwrites.

Literal component tests replay under one newly created isolated joined
tree. 21 identical shared paths, 358 joined files. After execution the
verifier checks the full exact file inventory hash map, including names.
The final observed result is 45 component suites, 475 test methods,
49 exact CLI fixture comparisons, including 282/27 original joined
acceptance and 193/22 third-cycle acceptance. Standalone L20 and L20-B
verifier tests intentionally excluded, as those require frozen separate
inventories. No provider calls, live-data claims, main merge, runtime
installation, deployment, or general-purpose arbitrary command execution.
Only reviewed synthetic evidence behavior at these source pins.
