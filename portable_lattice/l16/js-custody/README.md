# L16-D independent JS offline custody consumer

Synthetic inputs only. Fixed stdin JSON {operation:"restore",inventory:...} exactly consumes L16-B Python split format. Before returning canonical source base64, verify schema/pins, source size and SHA256, every line's positive length/ordinal/canonical base64/SHA256 and physical LF boundary. Recompute pinned L16-C JS quarantine projection and compare exact input digest, counts, rejected reason/ordinal/hash, accepted ordinal/hash, and line classification. Accepted record payloads are independently parsed from restored physical line and compared with supplied receipt using strict typed structure, not merely hashes. Restricted accepted scalars: Unicode JSON strings, null, Boolean, safe signed integer decimal tokens (no floating lexemes, exponent, negative zero, or unsafe integer tokens). Unsupported accepted records refuse, not silently ignored. Rejected raw bytes can contain arbitrary values. Projection and restricted record validation are not universal Python receipt equality or provenance authentication. Hashes/base64 do not provide encryption, privacy or authenticity. Do not publish private raw custody receipts. No network, provider, browser/device or live-data claim.

Input max 16 MiB, source max 2 MiB, 10,000 lines, strict UTF8 inventory, duplicate keys refused, exact integer token bounds. Pure module uses Web Crypto + standard atob/btoa, no Node imports. Fixed Node CLI returns source only after verification. Pinned L16-B remote-readback ZIP 641ed491d31c9732aba2be189658993a7fe0ea6de4c99e7df61059b4543dd648 plus L16-C remote-readback 410d444a9934f8de8212436ccce06e16c6db7cc78fdaf31f3cb82ae58f054604, #83 parent 1b097cf9a506687fa45f7569e13a072db8241112, claim #1 8247745479.

Run from extracted root:
```
node portable_lattice/l16/js-custody/cli.mjs < portable_lattice/l16/js-custody/example.json
PYTHONDONTWRITEBYTECODE=1 python -B portable_lattice/l16/js-custody/test_custody.py
```
Five methods, 112 actual Python split -> JS restore -> Python restore paired synthetic cases (100 seeded +12 boundaries), independent physical byte segmentation, 15 injected tamper cases, 8 unsupported/malformed envelopes, exact sample fixture. No source dependencies changed.
