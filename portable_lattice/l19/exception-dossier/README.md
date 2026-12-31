# L19 V3-A: accessible evidence exception dossier

A fixed, offline producer joining three **separately verified** mathematical
receipts from supplied synthetic inputs: L03 UTC point-grid observation,
L09 half-open intervals and L18 closed measurement-bound compatibility
frontier. A dossier is not synchronization, completeness, a measurement
truth verdict, source ranking, or a blended evidence-quality score.
No browser/device adoption, live data, native route, external dependencies,
registry updates, deployments or arbitrary dispatch.

Run from standalone verified source ZIP root:

```sh
python -B -m portable_lattice.l19.exception-dossier.dossier < portable_lattice/l19/exception-dossier/example.json
python -B -m unittest -v portable_lattice.l19.exception-dossier.test_dossier
```

Input has exactly `grid`, `interval`, `frontier`. Each section has
exactly these five keys:

- `source_id`: distinct nonblank caller label, <=128 UTF-8 bytes, no
  Unicode Cc/Cf/Cs/Zl/Zp controls. Not authenticated source identity.
- `dimension`: respectively `utc_grid_points`,
  `caller_integer_duration_units`, `closed_measurement_bounds`. The
  L09 number line is caller integer duration units, not silently UTC
  seconds. L18 unit comes from homogeneous literal validated claims.
- `request`: corresponding exact pinned producer request, or `null`
  when explicitly not supplied. See synthetic example.
- `source_binding_sha256`: lowercase SHA-256 of canonical JSON object
  with EXACT keys `source_id`, `dimension`, `request`.
- `receipt_sha256`: lowercase SHA-256 of canonical producer result, or
  `null` only for null request. All nonnull requests are actually
  recomputed using exact pinned producers and digest-checked; no caller
  receipt counts are taken on trust.

Canonical JSON: Python stdlib sorted keys, ensure_ascii=true, separators
comma/colon, allow_nan=false, no terminal LF for hashes. The output wire
adds LF. Canonical binding is content integrity relative to the provided
declarations only; a caller can recompute a different label/request and
digest, so no authenticity or provenance guarantee follows. A mismatching
binding, wrong dimension, duplicate source label, duplicate interval ID,
duplicate/ambiguous frontier row, incompatible literal frontier context,
malformed schema, bad digest, invalid UTF-8, duplicate JSON keys,
noninteger JSON numeric tokens or oversize request fails closed, exit 2
with one sanitized stderr JSON error and no stdout or partial dossier.
L03 repeated observations are intentionally counted rather than refused.

A null request remains "unavailable: not supplied", not known zero.
L03 zero expected points and L09 zero duration display unavailable
fractions with their actual zero counts; nonzero denominators may have
observed/covered numerator zero. L18 all-disjoint is no multi-source
compatibility, and lack of a full intersection is not a data-integrity
failure or a claim of false sources. Context-incompatible rows refuse
rather than being silently compared or substituted with zero. All L18
regions are counted; the displayed witness table may be bounded. Minimum
exclusion cardinality is hypothetical mathematics; no deletion occurs.

Output is machine model plus accessible static HTML and equivalent
plain text. Separate headings/tables, captions, explicit textual status,
column/row header scopes and visible source/dimension/digest bindings.
Input strings are escaped exactly with stdlib html.escape; no active
input markup, scripts, external URLs/assets, browser runtime, link
generation or active formula execution. Fixed static CSS gives high
contrast and horizontally scrollable sections, not a real-browser
rendering guarantee. The plain text includes matching tab-separated
rows. Machine, HTML and text have exact SHA-256 hashes. Label control
rejection follows Python Unicode database; future runtime versions may
differ for newly assigned/control characters.

Bounds: 1 MiB raw and canonical request; 1 MiB serialized result; exact
upstream domain caps; at most 32 deterministic witnesses per section and
8 source IDs per frontier region, omitted witness/member counts visible.
All summary counts remain complete for supplied validated data even when
display witnesses are truncated. No raw external data, files or secrets.

Verification includes independent physical UTC grid/interval brute
counts and exhaustive small closed-bound subset maxima against the
actual composed dossier; exact fixture CLI; HTMLParser semantic
table/header/caption/escaping checks and plain-text row equivalence;
source binding, receipt, context, ID, duplicate, unit and transport
refusals. This is synthetic offline qualification only.
