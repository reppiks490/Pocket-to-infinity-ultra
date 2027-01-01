# L10-V4-O — explicit disposition report reconciliation

Fixed ordinary synthetic-data report audit beyond M and N. Actual M
reconciles supplied survey/analytic arrays and exact explicit caller
ordinal bijection; original L10 accounts for static eligibility,
invitation and disposition. This consumer compares an **externally
supplied claimed report** to exact counts on a caller-declared scope.
No exclusion reason grouping (N owns that), field quality threshold,
population/eligibility/identity inference, standardized rate,
causal/representativeness claim, imputation, report modification,
publication decision, recommendation or actual selection/action.

Exact input {availability_request,availability_stdout_sha256,report}.
Original M request including exact actual original survey and analysis
stdout pins; outer M pin is complete actual canonical sorted ASCII
stdout SHA256 including LF. report exactly {eligibilities,domain,
claimed_domain_count,claimed_disposition_matrix,metric_claims}.
eligibilities explicit nonempty distinct subset of literal eligible,
ineligible, unknown. domain literal all_records or invited_only.
Both selections are caller-supplied, never inferred or changed.
Outside eligibility (all rows of unselected eligibility) and outside
invitation domain (selected eligibility not invited under invited_only)
are disjoint residual matrices. They plus included matrix conserve all
supplied records, no silently dropped exclusions or noninvited rows.

Claimed domain count integer0..256. Exact 5×4 claimed matrix:
not_invited, invited_none, partial, complete, excluded, each named
availability all_observed, absent_only, null_only, absent_and_null,
each integer0..256. All mutually exclusive. Claims need not actually
conserve or equal supplied counts: wrong but well-formed report becomes
diagnostic mismatch, not malformed request. Matrix sum vs claimed
domain denominator independently checked, exact actual vs claimed
matrix cells and denominator separately reported. Ineligible and unknown
retain their own full and included ledgers, not quietly recategorized.
No raw IDs, fields, reasons or input ordinal pair emitted.

metric_claims ordered 1..6 distinct explicit metric labels with exact
{metric,numerator,denominator,ratio}. Raw counts integer0..256;
ratio null or canonical reduced nonnegative rational string within
[0,1], numerator/denominator each at most256. Fixed actual metrics:
- invited_over_domain: invited / all included domain rows;
- complete_over_domain: complete / all included domain rows;
- nonexcluded_recorded_over_invited: partial + complete / invited;
- complete_all_observed_over_complete: complete analytic all-observed /
  complete;
- nonexcluded_recorded_all_observed_over_nonexcluded_recorded: partial
  or complete analytic all-observed / partial + complete;
- excluded_over_invited: excluded / invited.
All denominators from the literal included domain. Excluded is
not part of partial/complete numerators. A valid observed denominator
zero yields ratio null, not zero. A positive denominator and zero
numerator yields string "0". Wrong raw numerator/denominator/ratio
flagged independently, including a coincidentally equal ratio.
Claim's own arithmetic checked separately: numerator ≤ denominator
and exact canonical Fraction (or zero/zero null); syntactically valid
incoherent arithmetic flagged, not interpreted as truth. Overall matched
only if matrix cells, denominator/conservation, all raw metric fields
and internal arithmetic exactly match. No authorization or real-world
quality judgement follows.

Three exact reviewed immutable runtime buffers preflight length/SHA before
activation; fixed M and original L10 CLIs from private same-byte staging.
M itself runs original L06 and 15 static stratum checks. Independently
recompute full original L10 response/invitation/reason and six fractions
for validation only (reason labels never returned), independently
reconstruct every M disposition/eligibility/availability cell using
actual caller explicit ordinal pairing. Verify original M counts and
four availability fractions, compare separate domain/report cube and
all residual partitions, exact fixed numerator/denominator formulas.
False, 0, empty text and signed real zero observed; absent/null distinct.
Canonical request and all actual receipt SHA labels retained just for
reproducibility, not privacy/authenticity guarantee.

Falsifiers true1/2 vs claimed2/4 equal printed ratio but wrong raw
numerator/denominator; same matrix total moved from complete to partial
while full conservation holds, wrong cell diagnostic; actual zero
denominator null vs incorrectly claimed zero ratio. Explicit eligible
and unknown scope, unselected ineligible and selected uninvited separate,
typed availability with caller reordered ordinal pairs, 4 independent
seeded direct cube/Fraction cases, actual 256 records/8 columns,
empty, malformed ratio/metric/scope/shape, stale and 3 valid-input
dependency marker gates. Eight new distinct tests, four fixed CLI
fixtures. Initial missing-entrypoint red then green, expanded controls;
no repeated upstream credit.

Bounds original M 256 records/1..8 columns, outer raw/canonical
≤3MiB+4096, M request≤2MiB+4096 and output≤64KiB, original L10 request/
output≤1MiB, final≤64KiB, fixed120s each and original nested bounds.
Strict UTF8, duplicate keys, original portable integer and finite real
lexical caps. Malformed request/stale receipt/pin static stderr exit2
no partial output. Valid mismatched report diagnostic exit0. Trusted
interpreter/OS/stdlib/entrypoint, not hostile sandbox. Synthetic only,
no actual private data, providers/network/install/credentials, registry,
native, merge, adoption or deployment.

Exact #138 93fe7c6e4248a16871749ca50b58cf4ccd3489cc and #124
84277d1ebfff23506f78992eec34dd42f4d84856; SOURCE_PINS lists direct
exact immutable original source blobs, all archive-only unchanged.
Lead retains integration review.

Replay from extracted root:
    P=portable_lattice/l10/disposition-report-reconciliation
    sha256sum -c "$P/SHA256SUMS"
    python -I -B "$P/test_disposition.py" -v
    for n in matched wrong-denominator scoped undefined; do
      python -I -B "$P/disposition_report.py" < "$P/$n.json" | cmp - "$P/$n.expected.json"
    done
