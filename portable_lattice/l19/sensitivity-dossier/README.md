# L19 V3-C — separate counterfactual sensitivity dossier

Fixed original offline reporting layer for two **separate** supplied-input
models; not a pooled survey/panel population, combined score, probability,
actual eligibility, actual retention, dropout or source completeness claim.
No actual data, population inference, source truth, policy action, native
registry/browser/device adoption, deployment or provider.

From the verified extracted source ZIP root:

    python -I -B portable_lattice/l19/sensitivity-dossier/sensitivity_dossier.py < portable_lattice/l19/sensitivity-dossier/example.json
    python -I -B portable_lattice/l19/sensitivity-dossier/test_dossier.py -v

The envelope has exactly survey and panel, each with exactly source_id
(distinct nonblank literal <=128 UTF-8 bytes; Cc/Cf/Cs/Zl/Zp control
characters refused), dimension, request (nonnull exact respective producer
request), source_binding_sha256, request_sha256, receipt_sha256. Survey
dimension is survey_joint_threshold_assignments; panel dimension is
panel_retention_completion_support. Binding digest is SHA-256 of ASCII
canonical JSON with exactly source_id, dimension, request. Request SHA is
canonical request digest. Canonical JSON is sorted keys, compact comma/colon,
ensure_ascii=true, allow_nan=false, no terminal LF. Receipt SHA is the actual
producer CLI raw stdout SHA-256 **including its terminal LF**. A hash alone
is not proof: recompute both exact producers from all seven exact pinned
source bytes then require exact output digest. Hash binding does not
authenticate caller or establish an external source. No supplied output
counts accepted. Invalid or stale receipt, malformed request, missing
source, wrong dimension or label, duplicated keys, floating/other JSON
numeric tokens, invalid UTF-8, size cap, producer refusal or timeout all
fail closed with sanitized error exit 2 and no partial stdout. Literal
selected horizon labels also reject control characters.

Survey table shows total hypothetical assignments; both denominator defined
vs either undefined (before and after separately, with overlap), joint
satisfying and defined nonsatisfying, each constraint and count, and
explicit feasible/infeasible/undefined-only status. Constraints are only
considered over both-positive denominators. If each individually attainable
but conjunction impossible, explicitly say so. No individual witness IDs,
assignment booleans, or implied choice. An undefined assignment never
becomes a failed threshold or zero rate.

Panel table shows independent vs caller-explicit eligibility-equality
coupled completion count, excluded completions, and per selected horizon
repeat/by_horizon/continuous counts, fixed roster fractions, eligible-count
bounds and exact eligible-conditioned ratio bounds, possible undefined
ratio, full exact joint (observed, eligible) support and excluded pairs.
The equality model restricts hypothetical completions, not observations.
Independent and coupled bounds are separately rederived from the producer's
exact pair support, with subset/difference and count invariants. Empty
roster or no positive eligible denominator renders Unavailable, never zero.
Even when defined bounds exist, possible undefined is explicit. All pair
support is retained, not a Cartesian product of marginal intervals.

Machine model plus escaped static HTML and matching tab-separated plain text
have exact SHA-256 hashes. Semantic table headers, row/col scopes, captions,
visible source/dimension/request/binding/receipt digest and textual statuses;
static CSS, no active markup/links/form/scripts/assets. No browser exercised;
semantic structure/escaping only, not measured screen reader or device
conformance. No raw individual roster IDs, state vectors or assignment
witnesses in result, though source and wave labels/digests can be sensitive.

Example is the actual pinned producers' falsifier: each survey constraint
individually attainable once but zero joint satisfying out of two both-defined
assignments; independent panel completions 9, coupled 5, excluded 4;
final continuous conditioned max 1/2 independent vs 1/3 coupled.
Two independent tiny assignment oracles (survey per-wave Cartesian+shared
filter, panel 3^U brute enumeration+equality filter) verify counts, full
support and bounds; twelve seeded combined cases, direct separate producer
CLIs, source/digest/role/refusal/empty/partly undefined checks, semantic
HTMLParser and matching plain-text rows. Seven disposable same-length
tampered-source and missing-source cases each refuse before activation;
exact restore reproduces byte output.

Trust boundary: exact seven original paths, byte sizes, SHA256 in source
and manifest. Bounded read size+1 and all preflight before any producer
activation. The exact checked bytes alone are staged under a fresh private
temporary directory; literal fixed Python -I -B CLI argv, sanitized
PATH/LC_ALL/TZ, no caller-selected path, module, dispatch or installed code.
Nested original B producers themselves recheck exact original dependencies
before executing the reviewed same bytes. Trusted interpreter/stdlib/OS
required, not hostile-host sandbox. Source dependencies embedded in ZIP
only, not loose proposed changes.

Bounds: 2 MiB raw and canonical wrapper, 4 MiB output; 30-second each fixed
producer CLI timeout; exact inherited L10 (1MiB input, up to 12 independent
binary unknown variables, 8 constraints, 4096 assignments) and L12
(512KiB input, up to 64 roster, 16 waves, 8 selected waves/U cells, 6561
completions) caps, and their output limits. No arbitrary dispatch.
