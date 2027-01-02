# L19 V3-B: verified contract and exception dossier companion

Fixed, offline producer combining the **actual recomputed** L13-V3-A
supplied scalar JSONL evidence contract and L19-V3-A exception dossier.
No blended score: accepted-valid/invalid rows, quarantined physical lines,
UTC point counts, caller-duration units, closed measurement bounds, and
unavailable/zero states remain separate. No source truth/authenticity or
external completeness, array inference, migration, native runtime,
browser/device adoption, registry changes or deployment.

From verified standalone source archive root:

```sh
python -B -m portable_lattice.l19.contract-dossier.companion < portable_lattice/l19/contract-dossier/example.json
python -B -m unittest -v portable_lattice.l19.contract-dossier.test_companion
```

The envelope has exactly `contract` and `dossier`, each with exactly
`source_id`, `dimension`, `request`, `source_binding_sha256`,
`request_sha256`, `receipt_sha256`. Dimensions are respectively
`accepted_jsonl_records` and `separate_coverage_and_compatibility`.
Source IDs are distinct literal declared labels, nonblank <=128 UTF-8
bytes, no Cc/Cf/Cs/Zl/Zp controls. Contract source label is also distinct
from the three inner evidence source labels. Labels not authenticated.

The `request` is the actual pinned producer request, not a supplied
receipt/table; both required top-level requests must be nonnull objects.
The L13 request includes canonical padded base64 source, exact original
source and actual accepted-row digests, and the explicit scalar contract.
L19-A requires its three role sections and their own exact bindings.
A valid inner L19-A null request explicitly reports unavailable, not zero.
No implicit missing or incompatible source substitution. See full exact
synthetic example.

Binding SHA-256 = canonical ASCII JSON with literal three keys
source_id, dimension, request. Sorted keys, ensure_ascii=true,
compact comma/colon, allow_nan=false, no terminal LF. Each request and
receipt digest follows the respective producer canonical dialect:
L13 UTF-8 ensure_ascii=false, L19-A ASCII ensure_ascii=true; otherwise
same sorted compact JSON rules. The companion recomputes each exact
producer result and verifies supplied request and receipt digests, plus
actual L13 inner source/accepted/profile evidence and L19-A inner
receipts. Original L13 field-HTML digest and L19-A machine/HTML/plain
text digests rechecked. Wrong binding/digest, wrong dimension, missing
request, malformed input, inconsistent nested evidence and incompatible
frontier context refuse with sanitized stderr JSON exit 2, no partial
stdout. A diagnostic producer result with violations is not a refusal.
Hash binding establishes consistency of supplied content, not independent
identity or source authenticity; digest and field labels can be sensitive.

Contract section preserves actual L13 conservation: lines=accepted+
quarantined and accepted=valid+invalid; field violation occurrences
separate from invalid row count. A zero accepted denominator yields
unavailable conformance/fraction rather than false zero; source
conformance is false if quarantined/invalid rows exist. Explicit empty
source vs quarantined-only vs partial quarantine vs accepted violations.
No raw source or scalar record values returned. Literal field labels
use JSON quoting for control safety and HTML escaping.
Three original L19-A machine role sections preserved exactly, including
their separate observed-grid, half-open duration and mathematical
closed-bound uncertainty meanings and capped witnesses.

Machine model, accessible static HTML and matching plain-text TSV tables
contain identical textual semantic rows, headings, captions, row/column
header scopes, explicit statuses and visible request/binding/receipt
digests. Fixed CSS only; no input-driven active links/scripts/assets.
Independent HTMLParser verifies semantic tables and escaping, not actual
browser rendering, visual contrast measurement or installed-device proof.
No browser was exercised. No active formula execution.

Literal ten reviewed upstream source paths, exact lengths and hard-coded
SHA-256 values are all preflighted before any of them is activated.
L19-A and its five dependencies compile exactly the same verified bytes;
fixed local import edges resolve to these in-memory modules only, no
global import-hook replacement, arbitrary path/module resolution, cached
bytecode or second source read. L13's own reviewed loader independently
rechecks all three exact standalone source pins before compiling those
same verified bytes. Its fixed literal paths cannot be selected by
request. This is not a sandbox for hostile interpreter/stdlib or
concurrent filesystem attacker. Missing/altered dependencies refuse
before activation, tested disposable same-length/oversize marker and
missing source; exact closure accepted. All original dependencies
included only inside the standalone archive, not loose proposed changes.

Bounds: raw and canonical wrapper 6 MiB, output 4 MiB, exact upstream
L13/L19-A limits. Strict UTF-8 JSON; duplicate keys, floating/nonfinite
outer numeric tokens and negative zero refused (source JSONL has its own
original L16 rules within base64). Zero extra dependencies. No provider,
external calls, credentials, arbitrary code or deployment.

Tests include 40 independent seeded synthetic row counts, accepted/invalid/
quarantine/empty and zero coverage distinctions, exact separate producer
CLI comparisons, nested/source/receipt tamper/dimension/identity/missing
refusals, exact raw wire and output control, semantic HTMLParser and
plain-text row oracle, and dependency gate controls. Actual synthetic
example JSON, HTML and text byte replay.
