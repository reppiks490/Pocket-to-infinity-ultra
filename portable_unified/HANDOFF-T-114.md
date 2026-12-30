# T-114 handoff — Signal Lab in the unified local MCP

## Starting point and boundaries

The T-114 code checkpoint began from branch commit
`674a74a82bcc53b94413a5cd2370f4e7fa630c61` (tree
`692d5bba34b2d6e209bf8614c0c24fa7740907c5`). That checkpoint carries main
snapshot `a41bd392e3211cb0533f07666ce6b1564b13e25e` and T-113 Signal Lab
commit `2c889032576cbe7e5c26627fe9369b0c37547ad7`. Before publication, the
isolated branch also incorporated latest main `77c4ba44d5de3d51e726cb699d94aca207732b96`, preserving its ACCESS, roster and task-board updates. No `main` write or live-site deployment was made.

T-114 exposes Signal Lab's existing local calculations through the reviewed
single-process gateway. It adds no provider, global registry activation,
credential, dependency install, or external action. The 207 prior gateway
routes remain present. The endpoint now has 248 unique names: the existing
207, all 40 exact Signal Lab descriptors, and the composed `lab.document`
route. Counts exclude tests, transports, aliases, and references.

## Implementation

`signal_lab/portable.mjs` is the fixed Node adapter. It accepts one known name,
uses Signal Lab's strict JSON parser and validated dispatcher, caps its input
at 500,000 bytes and its output at 4,000,000 bytes, and runs no shell or user
code. `lab.document` validates through the existing report plan and produces
a document specification. The unified Python gateway then calls its existing
bounded `html.report_create` operation. The returned static HTML includes its
content hash and analysis tables; it has no scripts or remote resources.

The unified manifest publishes closed input and output schemas. Its startup
inventory pins the adapter, all imported Signal Lab modules and the new
integration verifier. The independent Signal verifier checks exact schema
preservation, all 40 direct/unified output pairs, refusals, the composed route,
and readback through existing HTML tools. Signal Lab's Python report helper
now uses this one composed route and independently verifies hashes and table
contents.

## Changed files

The final branch also carries current-main updates to `ACCESS.md` and
`ROSTER.md`; `TASKS.md` retains these new claims and marks T-114 done.

- `ACCESS.md` (latest main)
- `ROSTER.md` (latest main)
- `lanes/signal-adapter.md`
- `portable_unified/HANDOFF-T-114.md`
- `TASKS.md`
- `portable_unified/VERIFICATION.json`
- `portable_unified/SHA256SUMS`
- `portable_unified/README.md`
- `portable_unified/manifest.json`
- `portable_unified/source_pins.json`
- `portable_unified/unified.py`
- `portable_unified/verify_signal.py`
- `portable_unified/verify_unified.py`
- `signal_lab/README.md`
- `signal_lab/report.py`
- `signal_lab/tests/documents.py`
- `signal_lab/portable.mjs`
- `signal_lab/SHA256SUMS`

The final branch ZIP, checksum and exact GitHub commit SHA are recorded in the
outer delivery after verification. This handoff is part of the complete source
archive; it does not replace the baseline or the separate T-113 handoff.

## Verification

At T-114 commit c8f55250e70a19d0be9869c96f1f659dc63f4945 (implementation 790d54d1958bf18588f4261665d013a20ba586d1), the full replay passed with an empty environment and separate Linux network
namespace. `portable_unified/VERIFICATION.json` is its machine-readable output.
It covers 248 descriptors across 23 suite sections, then compares existing
per-pack fixtures through the gateway. Its Signal Lab section records 40
standalone-versus-gateway result parity checks, 40 extra-field refusals, 41
MCP calls (the 40 calculations plus `lab.document`), three HTML readbacks,
unknown-tool and duplicate-JSON refusals, and 194 verified source pins. The
standalone document test also passed with HTML SHA-256
`868da886ba992bc1a0ded408290b3c2fdf90a8fd3415f43cc2bfecb60625b17a`; it
checked paired and flat traces, complete table readback, pin mismatch, and
tamper refusal. The offline UI build matches its sources byte for byte. Both
package checksum manifests pass. No provider or install was used.

Expected command from the repository root:

```sh
python3 -I -B portable_unified/verify_signal.py
python3 -I -B portable_unified/verify_unified.py
python3 -I -B signal_lab/tests/documents.py
```


## Merge and continuation

Review this branch against the stated parent and preserve the exact manifest
schemas. The T-113 implementation is already an ancestor of this branch. If
T-113 is merged first, check whether the merge retains its commit ancestry;
if it is squash-merged, rebase or reconstruct only T-114's listed changes on
the resulting target before merging. Do not replace the target with this full
source ZIP. After merge, rerun both commands above plus
`python3 -I -B signal_lab/tests/documents.py`. No deployment is included.
