# L10 — exact decimal nomination admission

A fixed offline consumer of actual L10 conditional change-pair membership (H). A mathematical pair can be a joint member but impossible to represent exactly in a finite decimal. Conversely, two individually supported marginal decimals need not form a joint member. This gate preserves both independent conditions before a caller may hand an exact nomination to a decimal-only consumer. It does not produce an approximation, modify the model, run L18 geometry, choose a pair, disclose rate values, infer eligibility, population, probability, or authorize real actions.

From source root:
    python3 -I -B portable_lattice/l10/exact-decimal-admission/decimal_admission.py < INPUT.json

Input exactly `{pair_request,pair_stdout_sha256,decimal_proposals}`. Original complete H request, exact actual H canonical sorted ASCII JSON stdout SHA256 including LF, and one ordered proposed decimal pair or null per original H query. Decimal token must be a string with optional +/− sign, 1–32 decimal integer digits, and optionally a dot and 1–32 fractional digits; no exponent, slash, numeric JSON token or other grammar. Literal +/− zero and leading/trailing zeros compare by rational value, not spelling. Null means no proposal. The original H rational targets remain canonical reduced fractions in [-1,1]. Strict JSON duplicate key and original integer token domain 0–12, no floating/nonfinite tokens; outer raw/canonical bound 1 MiB + 8192; H <=1 MiB + 4096, at most eight queries. No automatic rounding, widening or conversion.

Nine exact literal reviewed source lengths and hashes are preflighted, then same bytes staged and called via only actual H fixed CLI under an isolated interpreter. H's own exact nested receipts and preflights remain unchanged. The consumer verifies full actual H stdout digest, request hash, exact target hashes, ordinals, membership/count agreement and source safety flags. Independent exact Fraction arithmetic: for H's bounded rational support, a finite decimal within the 32 fractional-digit limit exists exactly when multiplying the fraction by 10^32 yields an integer. For supplied proposals compare both rational values exactly, never round. No raw target or proposal values output, only digests, ordinal, H membership and exactness/finite flags, and disposition. Hashes are not privacy/authentication evidence. Trusted OS/interpreter/stdlib, not a hostile-code sandbox.

`membership_withheld` when actual H has no joint hit (including empty or undefined, preserved separately); otherwise `not_finitely_representable`, `proposal_missing`, `decimal_mismatch` or `admitted_exact_decimal_pair`. Exact pair representation alone never admits a marginal-only pair. Null exactness when no proposal supplied, false if supplied and not equal. Malformed input, changed source, wrong actual H digest or invalid proposal grammar exit2 sanitized stderr/no stdout.

Falsifiers: actual H diagonal 0,1/2 has marginal-only cross pair even when finite decimals exactly match; (1/2,1/2) admits 0.50/0.500. Actual H 1/3 is a joint member, but proposed bracketing decimals cannot be exact; withhold. Empty and actual zero denominator remain distinct. Nine new test methods, eight direct integer-scaling controls via actual H, nine benign dependency drift controls, exact 32-fractional-digit and eight-query limits, malformed/rounding/wrong-pin tests. Four exact CLI fixtures. No L18 execution or geometric qualification, deployment, native route, source truth, or peer/lead approval.

Replay:
    P=portable_lattice/l10/exact-decimal-admission
    sha256sum -c "$P/SHA256SUMS"
    python3 -B "$P/test_decimal_admission.py" -v
    for n in finite nonterminating empty undefined; do
      python3 -I -B "$P/decimal_admission.py" < "$P/$n.json" | cmp - "$P/$n.expected.json"
    done
