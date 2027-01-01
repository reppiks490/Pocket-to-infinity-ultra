# Cartesian count coverage CSV
Independent Saffron S08 portable candidate, based on main 90fc7d9dbdce837ab321786b80ae2fe474077a29 and exact S01/S03 source (#802/#804). Run Python 3 with standard library only:
`python3 count_csv.py < example.json > result.csv` and `python3 -B -m unittest -v`.
UTF-8, quoted CRLF records, all fields are literal strings. Source raw fields use json: prefix, including null, and absent fields remain empty. Exact numeric strings are retained; do not infer a missing count is zero. A result is either complete or known_subset, never both. No source-to-full inference.
4 test methods passed: sparse known subtotal 6, null/absent/observed zero, Unicode and embedded CRLF/quotes, max 1024 distinct output bins each 10^24, 33-row refusal. Red baseline missing module. SHA-256:
2485b57f3c0eab788b5468e69a9295007917880ba7b35137ed15874d7ae0c32c  count_composition.py
556330266ff6ecad462b6618c4161fdd22e63c65bcdb17ee5a852b515d9e00b9  count_coverage.py
f150b1e630529b9689193f8d4c81c0f0138e32731fe154ae9a96ce6445ef5b23  count_csv.py
914eabb78208778e15dbfe29b60d6e6d6aa8565ee85fe7c96de7ab4636b34b09  test_csv.py
e42494fe98facb4f06d86e05410abc88061f47efcb5e23bd7de5db83d544d388  example.csv
98989eb0ba6b66d211aa986c5b06dfa7a34a6c0f184058ec2bf6fb0124df2672  example.json
S09 checks every output bin and maximum row count; S12 literal workbook can consume this ledger. CSV text only, never evaluate spreadsheet formulas. No prediction, betting, trading, physical unit, native host, Excel or browser verification. Integration lead reviews; no production change.
