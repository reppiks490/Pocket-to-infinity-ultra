# L19-G native v9 continuity
Claim #1 8251638132, exact #364 main
64cee0bbf864a68bc83098841e2e5c7b6b606d55, wrapper blob
be5e9ecabf66bd17cb79a64ff37ee995d3bd85f6. Prior evidence #145
head d147d4a72f150a2c3adabdce7c954dc246365ae4, original ZIP SHA-256 96660fdf2acaf03b727cafaa9a2864e96a5dc37fceb440dc0528f69c29cae372
independently matched saved remote bytes, length, Git blob and CRC.
54 linked compositions (162 native and 162 direct positive CLI calls), complete report HTML/text/digest and independent 290 interval segments, five tampered-receipt and one duplicate-key refusal, native exactly 1MiB accepted/plus one refused. Linked 1,568,039B receipt remains direct-pass/native-refuse. Entire prior receipt bytes exactly identical, not merely successful route. 173 actual native and 163 direct calls per run, not new methods. No JS variable-capacity binding or browser/device claim.

41 source identities independently rehashed against directly observed
exact v9 GitHub blobs; 40 literal imports, 37 unchanged exact previously
reviewed bytes, 2 new modules and one modified module reviewed in full.
44 static descriptors counted, not qualification of all routes.
No product edits or new methods. Existing case generation, oracle and
fixed CLI commands retained; updated pin table/inventory and claim
metadata only. Prior receipt preserved. No other route, MCP/list,
credentials, install, network/provider, browser/device, deployment or
live host/source completeness claim.

From this evidence folder:
```sh
sha256sum -c SHA256SUMS
python3 -I -B verify_receipt.py | cmp - evidence.expected.json
python3 -I -B witness.py /absolute/reviewed-native /absolute/reviewed-original > replay.actual.json
cmp replay.actual.json receipt.expected.json
```
Source files are referenced by exact immutable v9 pins, not embedded; obtain reviewed exact source and three original producer files separately, inspect as data first.
