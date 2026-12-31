# Lattice L20-M: two-source addendum, v4
Claim issue #1 comment 8247833919. Exact publication parent #150
6bc6a9a9c7c508684d9bd20a6035945366b0fb88. The frozen L20-I source
capsule (647 methods/70 fixtures) and L20-L first addendum (13/3)
are referenced by exact commit, path, length, SHA-256 and Git blob,
not duplicated. This is a separate immutable supplement, not a
replacement for those originals, joined tree, or runtime matrix.

Only two newly published functional JS source ZIPs are nested. Both
were downloaded directly from their exact GitHub commits with the
authorized connector, and matched length, SHA-256, Git blob SHA-1,
CRC and all individual nested file checksums. SOURCE_MANIFEST.json
records the exact two ZIPs and all 22 members.

| Mission | Additional distinct methods | Fixed fixtures | Scope |
| --- | ---: | ---: | --- |
| L13-D | 4 | 1 | Semantic dictionary delta; exact rational rates, integer margins, unavailable vs zero. Omits HTML/text and renderer/raw-request hashes; no full Python receipt or accessibility claim. |
| L16-D | 5 | 1 | Synthetic restricted exact bytes custody restore, physical lines and typed record identities. No private raw receipts, float/exponent/negative-zero/unsafe numeric tokens, authenticity, encryption or general provenance proof. |

9 distinct methods and 2 exact fixed fixtures add to prior 660/73:
**669 distinct methods and 75 exact fixed fixtures** across separately
verified capsules. Repeated generated controls, parity cases and verifier
tamper controls do not add to the distinct method/fixture counts.
No new functional product implementation is authored in L20-M.

From clean ZIP extraction:
```sh
cd portable_lattice/l20/source-addendum-v4
sha256sum -c SHA256SUMS
python3 -I -B verify_addendum.py
python3 -I -B verify_addendum.py --rerun > /tmp/l20-m-replay.json
cmp /tmp/l20-m-replay.json replay.expected.json
# Optionally validate the two independently obtained prior originals:
python3 -I -B verify_addendum.py --baseline /absolute/L20-I.zip --prior-addendum /absolute/L20-L.zip
```
The structural verifier does not execute nested source. The optional
replay uses already installed Python and Node, fixed allowlisted
entrypoints, isolated temporary extraction, synthetic fixtures only.
No network/provider calls, credentials, package installs, arbitrary
operation dispatch, live integration, browser/device, cross-OS,
production deployment, source truth or runtime matrix claim. Little
endian/Unicode/runtime behavior is only as tested; original pack limits
and nonportable domains are stated in their own readmes.
