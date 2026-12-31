# Lattice L20-N · immutable source addendum v5
Claim #1 comment 8248451875. Exact #150 parent
4f50266da288b77489a05532d6b65168b3f22abe, observed main
d96e8ebdf084be8aaf87b2188ba7153c61dd2775. Only the corrected L09-E
functional source original is nested. The frozen L20-I, L20-L and L20-M
originals are referenced with exact path, commit, length, Git blob and
SHA-256; their saved remote originals were independently checked for
CRC and exact identity. No older source archives are duplicated.

L09-E is an exact integer-domain variable-capacity interval ledger.
It distinguishes unknown capacity gaps from zero, applies simultaneous
start/end before the next half-open slice, supports exact BigInt
arithmetic for aggregate units, and reports only supplied declared
metadata. It is not a live scheduler, forecast or actual dispatch.
Five new distinct Node methods and one exact fixed CLI fixture add
to prior 669/75: **674 distinct methods and 76 fixed fixtures** across
separate immutable capsules. Actual replay also checks 133 positive
dual CLI full-byte comparisons, 9 exact refusals and 1271 independent
direct-scan segment controls. Those are not additional distinct methods
or fixed fixture credit.

The separate NATIVE_V5_EVIDENCE_INDEX.json records four previously
verified native v5 exact evidence archives (650 fixed request cases
total, including historical/regression controls). We rechecked saved
remote ZIP lengths, SHA-256, Git blobs and CRC and read the receipt
metadata only. These originals are not embedded or re-executed.
They do not add any product methods or fixed fixture credit. The
native snapshots are historical exact main daaab1b702d461363525f704d2b4dc624ab259f4,
not a current-main route claim. Pending L19-D and prior L20-K runtime
matrix are excluded.

From clean extraction:
```sh
cd portable_lattice/l20/source-addendum-v5
sha256sum -c SHA256SUMS
python3 -I -B verify_addendum.py
python3 -I -B verify_addendum.py --rerun > /tmp/l20-n-replay.json
cmp /tmp/l20-n-replay.json replay.expected.json
# Optional: verify independently acquired prior original archives
python3 -I -B verify_addendum.py --baseline /absolute/L20-I.zip --prior-addendum /absolute/L20-L.zip --prior-m /absolute/L20-M.zip
```
The fixed verifier validates source ZIP identity, CRC and all 16
member identities before optional synthetic replay. Source read as
data, fixed Node/standalone Python entrypoints, isolated extraction,
existing installed runtimes only. No installs, network/provider
calls, credentials, arbitrary dispatch, browser/device or cross-OS
claim, MCP activation, live host integration or deployment.
