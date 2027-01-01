# L17-V4-E — nominated scope evidence contract on a content-bound declared route

Fixed offline actual L17-D observed-route coherence and actual L07-M
literal reference-scope continuity. D validates one explicitly named
terminal→bridge→child declared graph route, checked row-array content
bindings and ordered FK contracts; M independently evaluates actual
reached typed bridge/terminal identities in caller nominated scopes.
Whole-table route pass/fail is not equivalent to scoped continuity.
No actual lineage, execution, identity/persistence inference, source
authenticity, ranking, remap, authorization, automatic action or policy.

Input exactly {coherence_request,coherence_stdout_sha256,scope_request,
scope_stdout_sha256,contract}. Unchanged D and M requests. Each digest
is SHA256 of complete actual compact sorted ASCII stdout including LF.
D's K request must be byte-equal under canonical JSON to the nested
M→L→K request, with same exact K stdout SHA. D's two sides already
require the identical caller named route with exactly three bound
datasets and two ordered FK checks; no graph mapping derived from
counts. Reorders, type differences, different supplied row arrays or
receipts fail closed even if alternate producer receipts are genuine.

Contract exactly {min_shared,min_joint_retained,max_joint_lost,
max_membership_unavailable,require_all_checked_pass_both}. Counts
are explicit caller integers 0..128 (not bool); last field literal
Boolean. Shared cohort is only the same explicit typed child identity
present in both supplied tables. The four numeric criteria compare
exact counts (inclusive thresholds). Each is withheld if zero shared,
even if a requested threshold is zero. Route criterion optionally
requires observed both whole-table route classes all_checked_pass:
failure is not_met, unreviewed without failure is withheld, both pass
met; not_requested is separate. Overall evidence disposition is
withheld when zero shared, otherwise not_met if a definite criterion
fails, otherwise withheld if any criterion is withheld, otherwise met.
This is solely a mathematical classification of a caller supplied
evidence contract, not authorization, operational decision, automated
repair or policy recommendation. Setting route requirement false
does not change the actual separate route classes.

Actual reviewed D and M fixed CLI are reexecuted with unchanged
inputs; all eleven literal immutable runtime source buffers preflight
length and SHA256 before either process is activated, same bytes
staged privately. Independent exact typed lookup from D content-bound
G row arrays with Boolean/int/real/text distinction and binary64 signed
zero, independent FK counts and status class compare every D side.
Recompute M roster, anonymous up-to-81 four-axis shared patterns,
whole/shared/added/removed marginal summaries, joint transition and
turnover counts. Unavailable on either axis remains unavailable even
when other axis is known OUT. Verify all patterns and exact counts
against actual M receipt. Exact declared scope coverage separately
counts nominated literal identity tuples absent, unique or duplicate
in each whole bound table, and unique literals actually reached by
supplied children; tuple counts (not row counts) conserve nominated
size. No raw values, identifier, route names, tuple witnesses or key
names in stdout. Digests and aggregate counts are reproducibility
labels only, not anonymity/privacy/authenticity guarantees.

Synthetic falsifiers: both routes all_checked_pass and same global
D/K summaries but nominated joint scope lost versus retained; an
unreachable bridge orphan independently fails whole-table route
while reached scoped member retains; nominated tuple absent or
duplicate is distinct from unique but not reached; known OUT
does not hide unavailable. Strict caller-supplied typed relationships
only. Independent seeded typed direct oracle; same-content binding,
threshold/duplicate/lexical refusal, 126 child + bridge + parent actual
128-row boundary, zero shared, eleven disposable benign changed-source
preactivation refusals. Eight new candidate methods; five exact CLI
fixtures; test-first missing entrypoint red. No repeat credit for
upstream methods or calls.

Bounds: D's exact 128 total supplied rows per side (M original ≤256
rows per table), up to16 distinct typed bridge and terminal tuples,
no null or missing tuple elements; raw/canonical outer ≤5MiB, unchanged
D/M nested caps, fixed producer stdout ≤1MiB, final ≤256KiB, fixed
360s producer deadlines and inherited nested caps. UTF8 strict,
duplicate JSON keys rejected, finite real tokens, integral lexical
length ≤17; no arbitrary module/path/dispatch. Pin mismatch exits2
static error; invalid receipt/contract/shape/bounds exits2 sanitized
error, no partial stdout. Fixed literal source only, not hostile-host
sandbox. No installs, live data, credentials, provider/trading,
registry, native activation, merge, deployment or adoption claim.

Original source #146 b389ba63050aa600188b64384f930f407e118bff
and #123 189fa53491d57b618724120584534d0039f5c7aa; SOURCE_PINS
lists exact direct immutable loose blobs. All11 exact same bytes as
reviewed source-only closure. No original dependency changes.

From extracted source root:
    P=portable_lattice/l17/nominated-scope-evidence
    sha256sum -c "$P/SHA256SUMS"
    python -I -B "$P/test_scope_evidence.py" -v
    for n in retained lost orphan unknown zero-shared; do
      python -I -B "$P/scope_evidence.py" < "$P/$n.json" | cmp - "$P/$n.expected.json"
    done
