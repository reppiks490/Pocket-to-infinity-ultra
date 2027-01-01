# L06-I: paired Boolean discordance and fixed-reference comparison

Actual H denominator audit on one explicitly supplied ordinary-data snapshot,
plus a two-by-two Boolean contingency table on each stratum's *same common
complete rows*. Two outcomes can have the same marginal rates and equal signed
difference yet have entirely different agreement. Distinct from H's
own/common/exclusive Boolean marginal counts, G's paired complete-support
membership across snapshots, and B's standardized missingness across
snapshots. No inference of pairing, population, causes, statistical tests,
selection, imputation, or values beyond the supplied rows.

Input consists exactly of denominator_request (the unchanged H request),
denominator_stdout_sha256 (SHA256 of H compact ASCII JSON stdout including
LF), and weights (exactly one explicit {stratum_id,weight} per original
stratum). Each weight is a nonnegative integer <=1,000,000 (not Boolean),
positive total; zero-weight strata are still validated and retained. H
validates the full supplied snapshot, both analysis definitions, absent/null
and every observed Boolean outcome; false is observed, not zero/missing.
Input wrapper max512KiB and total256 rows, max4 strata, H inherited max8
candidates. Strict UTF8, duplicate keys, invalid or oversized input, wrong
receipt, unknown/duplicate/empty weight set and invalid dependency all fail
closed exit2 static stderr/no stdout.

Exact private staged source buffers H, A and original L06 root all preflight
literal byte length and SHA256 before activation. Use fixed H CLI only
(-I -B, isolated temporary directory, reduced environment, 60s bounded
deadline); H itself recomputes A and root receipts. Trusted Python/stdlib/
OS and entrypoint required, not arbitrary-code or hostile-runtime sandbox.
No network, install, credentials, providers, registry/native or deployment.
No caller-selected source or dispatch. No loose dependency changes.

Independent raw complete-row membership verifies every actual H per-stratum
own/common/exclusive denominator and numerator, Boolean outcome states,
declared field IDs, and common signed difference. Count paired common rows in
TT, TF, FT, FF where left is first outcome, right second. Output each stratum:
membership, outcome states, four exact cells, denominator=sum(cells),
discordance_count=TF+FT, discordance_rate=(TF+FT)/denominator,
signed_difference=(FT-TF)/denominator = right-minus-left; rates exact reduced
Fraction strings or null if denominator zero. No row index or raw values.

Pooled summary adds observed common cells across all supplied strata;
reference summary weights each defined stratum's four cell rates by caller
fixed weight/total weight; reference cell rate vector sums to one and
reference discordance and signed difference derive from it. Any positive
weight with no common pairs explicitly withholds all reference rates; no
silent renormalization. Zero-weight strata do not affect reference, even
when empty, but contribute their observed common rows to pooled. No
probability, sampling, representativeness, exposure effect, bias correction,
or advice to prefer one denominator. These are arithmetic descriptions
under an explicit user-nominated reference, not a population estimate.

Falsifier: (T,T),(F,F) vs (T,F),(F,T), both marginals 1/2 and signed difference
0, discordance 0 vs 1. Weighted comparison example: stratum a one TF, b
three FT; unweighted observed pool right-minus-left +1/2, caller weights
3:1 give fixed reference -1/2. Empty positive stratum withheld separately;
same empty zero weight permits valid reference.

From source root:
    P=portable_lattice/l06/paired-discordance
    sha256sum -c "$P/SHA256SUMS"
    python3 -B "$P/test_discordance.py"
    for n in example-concordant example-discordant example-weighted example-empty; do
      python3 -I -B "$P/discordance.py" < "$P/$n.json" | cmp - "$P/$n.expected.json"
    done

Eight methods incl. 12 seeded independent paired raw-row controls, one
actual256-row cap, malformed/weight/receipt refusal, changed/missing exact
literal source preactivation, and empty/zero-weight cases. First
disagreement test failed before implementation as missing CLI; full actual
eight-method suite passed. No repeated upstream test-method credit. This is
local synthetic source-only evidence, no claim or public source write in
this phase. Origin #124 exact 81cae9801fd17b4279f1f1d837260b845a954b82,
observed main 8eccbf8accd75897d6ab3f2a793e264984e1e885.
