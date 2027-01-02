# L06-B — fixed-reference stratum-standardized missingness

Original offline Python 3.10+ standard-library audit using the exact
reviewed L06 report for each supplied stratum and snapshot. It compares
crude (pooled) rates against a caller-declared common weighted reference,
unlike pairwise L06 co-occurrence or survey invitation auditing.

From source ZIP root:
```sh
python3 -B -m portable_lattice.l06.strata.stratum_audit < portable_lattice/l06/strata/example.json
python3 -B -m unittest discover -s portable_lattice/l06/strata -v
```

One strict UTF-8 JSON object of up to 2 MiB exactly contains:
- columns: 1–32 distinct literal column names (L06 scalars and names apply).
- before, after: each list 1–32 distinct `{"stratum_id":"id","rows":[...]}`.
  IDs are explicit, nonblank text ≤128 UTF-8 bytes; before and after ID
  sets must be identical, regardless of list order.
- weights: exactly the matching unique IDs and caller-declared
  `{"stratum_id":"id","weight":integer}` records. Nonnegative literal
  integers ≤1,000,000; positive total. Booleans do not count as integers.

Before/after total row limit 1,000 each. L06 validates every scalar field
in every stratum, including zero-weight strata. Output bound 4 MiB + LF.
Malformed envelope/duplicate JSON key/duplicate ID/unknown or missing
stratum/invalid field or weight/limit violations refuse with a fixed JSON
stderr, exit 2, empty stdout. API: audit(columns,before,after,weights).

For each column and state (absent, explicit null, observed non-null,
unobserved=absent+null), pooled rates = sum state counts / sum row counts
across all supplied strata including zero-reference weights.
Standardized rates = sum(weight × within-stratum rate) / total weight,
computed using exact reduced Fraction, never floats. A positive-weight
stratum empty in either snapshot makes *both* standardized sides
unavailable, with an explicit reason list. No silent renormalization.
Zero-weight strata are retained and counted but do not contribute to the
reference. Pooled rates are independently unavailable for empty pooled side.
A true reversal is opposite strict increase/decrease, never equality; it
is null when either direction is unavailable. Direction uses exact fractions.
L06 per-stratum profiles distinguish absent/null and observed; output only
counts and a canonical SHA-256 of the pinned L06 report (sorted/compact
ASCII JSON, no newline), not scalar row values. Stratum and column labels
are retained as input-sensitive identifiers. Partition conservation checked
for actual row counts and any available exact standardized rate vector.

This is arithmetic on supplied synthetic observations and explicit weights.
No inferred groups, imputation, causal effects, statistical significance,
source completeness, population representation, or clinical or deployment
claim. No provider, registry, network, execution of input or writes.
Synthetic example exhibits an unobserved-rate reversal: pooled 4/13→8/13,
fixed reference 11/20→2/5. Includes zero-weight contribution to pooled rates
but not the reference. Six tests include 100 randomized exact Fraction
oracles, analytic reversal, empty-positive and zero-weight cases, 24 invalid
requests and stable ordering. The source archive includes the exact original
reviewed L06 module; integrated source imports its sibling.
