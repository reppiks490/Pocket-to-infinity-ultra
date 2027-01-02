# L06-C — exact cross-language stratum missingness arithmetic

Independent pure ECMAScript ES module implementing the L06-B mathematical
projection. Fixed separate Node CLI; pure core has no Node imports, external
I/O or Python dependency. The exact reviewed L06-B and original L06
Python modules are included only for parity replay. Node v24.24.0 and
Python 3.12 tested locally; no browser/device/native app execution claim.

From source ZIP root:
```sh
node portable_lattice/l06/js-strata/cli.mjs < portable_lattice/l06/js-strata/example.json
python3 -B -m unittest discover -s portable_lattice/l06/js-strata -v
sha256sum -c SHA256SUMS
```

Same explicit L06-B input shape: columns (1–32 literal distinct names);
before and after lists of unique stratum_id and row arrays (matching IDs,
1–32 strata, total ≤1,000 rows on each side); weights exactly one unique
matching record per stratum with literal nonnegative integer weight ≤1M and
positive total. UTF-8 name/ID ≤128 bytes, bounded flat scalar observations,
128 distinct fields per stratum, 4,096-byte string values. Strict input
2 MiB, output ≤4 MiB + LF. Duplicate JSON keys, malformed UTF-8,
invalid scalar/range/stratum/weight/field or bounds refuse fixed stderr
JSON exit 2, no stdout. Decoder keeps lexical integers as BigInt and
floating tokens as Number; weights require integer lexical form (1.0,
1e0, booleans refuse). Floating row values merely count as observed;
integer scalar range is ±(2^53−1), nonfinite floating values refuse.
The pure module exports decodeRequest(text), audit(columns,before,after,
weights), serialize(result). Direct callers supply BigInt weights.
Per-stratum compact row byte budget uses a Python-style float spelling;
rare platform shortest-representation ties are not a claim of universal
lexical acceptance parity. Exact arithmetic projection is verified on
specified fixtures and tests.

Every stratum retains separate absent key, explicit null, observed non-null
and unobserved (= absent+null) counts and denominator. Pooled ratios use
all supplied rows (including zero reference-weight strata). Standardized
ratios use common reference sum(weight × within-stratum rate)/sum(weight)
with exact BigInt fractions reduced by Euclidean gcd; output serializer
emits BigInt numerator/denominator as exact JSON integer tokens, even above
2^53. A downstream JS Number-based JSON reader would lose exactness for
large integers; use this core or an exact JSON integer reader. A positive-
weight stratum with no rows on either side makes both standardized sides
unavailable, no renormalization. Zero weight remains pooled only. Reversal
means opposing strict increase/decrease; null when either direction
unavailable. Exact integer cross-products evaluate direction and
conservation. No imputation, inferred stratum membership, causal/population
inference, source completeness, significance, data provider, network,
install or dynamic execution. Only synthetic supplied data.

Verified mathematical projection includes all original L06-B output except
the full original L06 report SHA-256 in each side summary; those hashes are
not reproduced by independent JavaScript. Test compares canonical parsed
JSON with exact integers and types. Five methods: 120 paired actual
Node/Python valid cases (110 generated, exact sample, 9 boundaries,
including prime denominator case >2^53); 80 independent Fraction oracle
cases; 26 malformed/lexical/boundary cases rejected by both actual CLIs.
Analytic sample catches pooled 4/13→8/13 vs standardized 11/20→2/5.
