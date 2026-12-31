# Lattice L05-E: independent native v5 revision-sequence witness

Claim #1 comment 8248074076; exact integrated main
daaab1b702d461363525f704d2b4dc624ab259f4. Evidence only, no product code
change. Direct execution is limited to the original L05 standalone
revision_audit.py and the exact v5 CLI's data.revision_sequence_audit.
The independent oracle computes set complement gaps, globally conflicting
revision IDs, coordinate conflicts, duplicates, contiguous repeats and
backward-search reversions. It checks complete parsed semantic output,
not byte order (standalone sorts JSON keys; wrapper preserves its order).
For short windows a direct brute-force set witness also verifies gap
ranges; huge windows use bounded arithmetic endpoints. Exact CLI raw
limit is 1,048,576 bytes versus 4 MiB standalone; one deliberate
1,048,577-byte padded JSON case is expected to succeed standalone but
refuse natively. Synthetic case generator fixed seed 521941; requests and
canonical semantic outputs indexed by SHA-256. No duplicated exact upstream
verify_v5.py request samples; do not count each transport execution as a
distinct method. No new functional product methods, no live/provider
source truth, no deletion/immutability or newer continuity operation
claim. IDs/digests in returned conflict evidence are not anonymity.

Acquire all exact files in MANIFEST.json from the pinned GitHub commit
under portable_pepe/native_data, and original producer from the exact
#111 commit/path. SHA/checksum verification is prior to execution; review
as data first. From this evidence directory:
```sh
sha256sum -c SHA256SUMS
python3 -I -B verify_native_revision.py /absolute/native_data /absolute/original/revision_audit.py > /tmp/l05-e-replay.json
cmp /tmp/l05-e-replay.json receipt.expected.json
```
No installs, credentials, arbitrary dispatch, MCP activation, registry,
network beyond authorized GitHub source reads, live runtime or host
integration. Source is referenced by exact commit/blob and not duplicated
in this evidence-only ZIP.
