# L15 V3-B: higher-order parent joint support

Compare actual co-occurrence within eligible object parent instances under a
fixed explicit typed nested path and immediate-child contracts. The example is
a falsifier for marginal or pairwise inference: before has {}, ab, ac, bc;
after has a, b, c, abc. Every singleton and pair has unchanged parent support,
but all-three support increases from 0/4 to 1/4. No imputed parent, schema,
causal dependence, value equality, array identity or completeness inference.

From verified extracted ZIP root:

    python -I -B portable_lattice/l15/parent-joint-support/joint_support.py < portable_lattice/l15/parent-joint-support/example.json
    python -I -B portable_lattice/l15/parent-joint-support/test_joint.py -v

Exact request keys: before and after are document arrays; parent_path uses
literal tagged key, exact index, or any_index true; empty path selects
document roots. child_contracts is 1..8 unique explicit contracts with key,
allowed_kind, required, nullable, cardinality; semantics match L15 V3-A.
Only object parents are eligible, and missing/null/wrong-kind parents never
become phantom objects. Required absence violates; optional absence conforms;
permitted null conforms but never counts nonnull. Cardinality checks only
a matching nonnull array under an explicitly declared bound. Literal keys
including empty, astral, dots and slash retain their exact identity.

For each of 2^n-1 nonempty subsets of declared children, and for present,
nonnull, conform separately, report the number of qualifying eligible
parents and number of supplied documents containing at least one **single**
qualifying parent. The document support algorithm unions qualifying subsets,
not child masks across different parents. Rates report parent/eligible-parent,
document/all-supplied-document and document/eligible-document denominators,
exact integer fractions (null when denominator zero). Delta counts are
after minus before; fraction deltas reduced as exact signed rationals (null
if either corresponding fraction is unavailable).

For each side and each condition, frontier lists inclusion-minimal zero
observed parent support subsets with every immediate proper subset positive.
Each witness reports the positive proper-subset counts at both levels,
including the empty subset as eligible parent/document baseline for a
singleton; the zero subset itself has zero parent and document support.
If no eligible parents, frontier is null, not incompatible; an empty list
instead means no such minimal zero support subset among observed parents.
This is bounded observed incompatibility, not a logical impossibility,
schema restriction or population statement. No parent or scalar value echo;
explicit contract keys and digests still require thoughtful handling.

Trust boundary: hard-coded two exact reviewed dependency paths, sizes and SHA
pins. The bytes checked are the only ones staged into a fresh private
directory before literal isolated Python parent-context CLI invocation.
That producer's root compare validates all supplied documents, even
unselected branches; parent-context independently establishes eligible
parent/document denominators and singleton support. This implementation
separately enumerates parents, checks denominator/singleton equivalence,
support bounds and subset monotonicity. The report carries actual pinned
CLI stdout SHA-256 and root-shape digest. No arbitrary dispatch, network,
installation, external source, registry or activation beyond fixed CLI.
The subprocess environment is reduced to PATH/LC_ALL/TZ.

Inherited combined caps: 1 MiB raw and canonical input (the derived parent
context request must also fit), 1000 docs per side, 20k nodes/4096 paths,
24 depth, 128-byte keys/4096-byte text, 1000 array items, exact portable
integer ±(2^53−1), finite reals <=512 token chars; 2048 terminals and 8192
expansion states per side. 8 child contracts (255 subset rows); 4 MiB
output, 30-second pinned CLI timeout. Strict duplicate keys, malformed
UTF-8/nonfinite/overflow refused. Invalid input exits 2 sanitized stderr,
no partial result; dependency mismatch exits 2 distinct sanitized error.

Actual tests include independent direct recursive subset oracle over 40
seeded datasets, parity counterexample, document existence vs pooling,
optional/nullable/cardinality, lack of eligible parents, literal typed
paths, eight-child full lattice, 2048 terminal cap, refusals, pinned
producer stdout identity, dependency tamper/missing refusal prior to
activation, contract order and no scalar-data echo.
