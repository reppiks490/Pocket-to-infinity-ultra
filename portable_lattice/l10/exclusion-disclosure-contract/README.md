# L10-V4-N — supplied exclusion disclosure reconciliation

Fixed offline synthetic report-count audit. Actual L10-M links supplied
survey and analytic arrays by a caller-declared complete ordinal
bijection, with actual original L10 and L06 receipts and every static
eligibility/invitation/disposition stratum. M does not disclose or group
exclusion reasons. This consumer reconciles a caller's proposed reason
group **counts**, not inferred quality, eligibility, representation,
population, causal inference, identity, actual selection, standardized
survey rate, recommendation, report mutation or automated action.

Exact request {availability_request,availability_stdout_sha256,
reason_groups,unmapped_policy,unmapped_claim}. availability_request is
exact original M request, including whole survey/analysis requests and
their raw stdout SHA256 including terminal LF. Caller outer M digest is
also exact whole stdout including LF. Actual M and original L10 survey
flow reexecuted on exact supplied requests. Three exact literal source
length/SHA pins checked before either activation and same held buffers
staged privately. Actual M invokes L06 root and M's 15 independent
stratum checks; no upstream replay credit. No caller source paths,
arbitrary dispatch, network/install.

reason_groups is ordered 1..8 objects {codes,claimed}; each codes array
1..16 distinct literal reason codes with root grammar [a-z][a-z0-9_]{0,63}.
No repetition across groups, no inference, normalization or automatic
grouping. Each claimed object exactly eligible/ineligible/unknown, each
{excluded,all_observed}: integer0..256, all_observed≤excluded. These are
caller proposed counts, not values assumed true. All unmentioned codes
are a separate anonymous residual; unmapped_claim same exact count
grammar. Policy literal strict/disclose. Strict with any actual unmapped
excluded rows yields withheld_unmapped, even if count claims all match;
disclose requires the same explicit residual count reconciliation.
Other cases matched/mismatched based on exact all cell matches. Valid
claims that do not match return a diagnostic, not malformed request.
Invalid/non-disjoint grouping or impossible claim shape refuses.
No recommendation that strict or disclose is appropriate.

Independently reconstruct entire original L10 flow including six exact
fractions and every reason-by-eligibility count, all 15 M static strata
and four M descriptive availability denominators using caller's exact
ordinal bijection. For **excluded** rows only, partition the linked
analytic availability categories all_observed, absent_only, null_only,
absent_and_null by exact supplied reason group or residual and static
supplied eligibility. Verify category counts conserve each actual M
excluded stratum and original L10 reason totals. Nonexcluded rows never
grouped as exclusions. Unknown and ineligible remain separate, no
inferred classifications or population. False, zero, empty text and
signed real zero remain observed. Absence and null separately retained.

Output group ordinal (no code names), each static eligibility actual/
claimed counts and match flag, availability categories, exclusion count
over all invited in that supplied eligibility stratum as exact raw
numerator/denominator/reduced rational string. Zero invited denominator
null ratio, distinct from zero exclusions in positive denominator.
Residual and eligibility-level full exclusion/invitation counts
explicit. This does not credit excluded in partial/complete numerator.
Input and actual receipt hashes for reproducibility; no raw reason
codes, IDs, field names, values, ordinals of source records or
individual witnesses output; hashes/counts may still be guessable.
Synthetic/public-safe only. No alteration of actual classifications,
disclosures, data, report, user permissions or action.

Falsifiers: same actual M input and counts but one caller claims wrong
all-observed count, or leaves an actual reason unmapped; strict
withholds versus explicit disclosed residual count match. Exact typed
caller ordinal relation and static eligibility unknown/ineligible
counts distinguished; literal duplicate code across groups refuses.
Actual 256-record, 8 groups×16 code boundary, zero invited vs actual
zero fraction, four seeded independent direct reason/availability
oracle cases, stale receipt, malformed claim/cap and three valid-input
benign changed-source pin gates. Eight new actual methods and four exact
CLI fixtures; test-first missing entrypoint red then green and expanded
controls. No repeated upstream credit.

Bounds original M 256 records/1..8 columns, original 1MiB producer
requests, outer raw/canonical ≤3MiB+4096, M ≤2MiB+4096 request/64KiB
stdout, survey ≤1MiB input/output, own ≤64KiB stdout; fixed120s per
producer and existing nested deadlines. UTF8 strict, duplicate keys,
finite real tokens max620 lexical chars and portable integer range;
invalid claim/receipt/source/pin static stderr exit2/no partial stdout.
Trusted interpreter, OS, workspace parents and stdlib; not hostile
sandbox. No registry/native/host activation, credentials, live/private
data, merge, deployment or adoption.

Original #138 389e1bc70befd83cad069e9353c6633e97e0ed0f and #124
c576e0e730d37a71f8634749bf7c6823845a8693. SOURCE_PINS lists direct exact
immutable source bytes/blobs/SHA; all original sources archive-only.
Lead retains integration review.

From extracted root:
    P=portable_lattice/l10/exclusion-disclosure-contract
    sha256sum -c "$P/SHA256SUMS"
    python -I -B "$P/test_disclosure.py" -v
    for n in matched mismatch strict-unmapped empty; do
      python -I -B "$P/exclusion_disclosure.py" < "$P/$n.json" | cmp - "$P/$n.expected.json"
    done
