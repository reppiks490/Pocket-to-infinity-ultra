# L19-F native v8 continuity
Claim #1 8250464330, exact #340 main
db0b6da960390bb640a1d09b0a73bb60f70e61ae, wrapper blob
cce25a34dc29b97a8abab03416de867aa5f4c27e. Prior evidence #145
head 5b292cbca96bd5e838801b7e19e6d3a3ef581296, original ZIP SHA-256 f9c6155eadcd05f862720e18ecd21b1b3c4cb07352b5e62498f659a5ea9760af
independently matched saved remote bytes, length, Git blob and CRC.
54 linked compositions (162 native and 162 direct positive CLI calls), complete report HTML/text/digest and independent 290 interval segments, five tampered-receipt and one duplicate-key refusal, native exactly 1MiB accepted/plus one refused. Linked 1,568,039B receipt remains direct-pass/native-refuse. Entire prior receipt bytes exactly identical, not merely successful route. 173 actual native and 163 direct calls per run, not new methods. No JS variable-capacity binding or browser/device claim.

39 source identities independently rehashed against L01-K exact v8
GitHub pin set; 38 literal import pins, prior reviewed source closure.
No product edits or new methods. Existing case generation, oracle and
fixed CLI commands retained; updated pin table/source inventories and
historical claim metadata only. L09 static import allowlist expanded
only for reviewed stdlib csv/io/calendar modules. Prior receipt preserved.
No other route, MCP/list, credentials, install, network/provider,
browser/device, deployment or live host/source completeness claim.

From this evidence folder:
```sh
sha256sum -c SHA256SUMS
python3 -I -B verify_receipt.py | cmp - evidence.expected.json
python3 -I -B witness.py /absolute/reviewed-native /absolute/reviewed-original > replay.actual.json
cmp replay.actual.json receipt.expected.json
```
Source files are referenced by exact immutable v8 pins, not embedded; obtain reviewed exact source and three original producer files separately, inspect as data first.
