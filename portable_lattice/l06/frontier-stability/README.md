# L06-V3-B — complete-case frontier stability across supplied snapshots

Fixed offline comparison of two independently supplied complete-case support/cost snapshots.
Distinct from one-snapshot L06-A frontier, missingness matrices and threshold-only reports.
No row identity matching or pairing, imputation, population inference, causal/explanatory
claim, source completeness, actual column selection or data mutation.

Input exactly before and after, each original L06-A {required_columns,candidates,strata}.
Required column set, optional candidate names with exact nonnegative integer cost, stratum
IDs and each minimum_complete threshold must be identical across sides after normalization
of order by the actual upstream audit. Different data rows and counts allowed. No hidden
default or mapping. A valid but incompatible literal contract explicitly refuses
CONTRACT_MISMATCH; malformed/bound inputs refuse INVALID_INPUT; no partial stdout, exit2.
Bound eight candidate columns (256 subsets), four strata, 256 combined rows independently
per side, 512 KiB raw JSON, 4 MiB output, inherited total <=32 named columns, field,
scalar, integer exact range and nonfinite-domain restrictions. Duplicate keys refused,
all row fields validated even if not selected. Row order, required/candidate declaration
order and strata order have no identity meaning.

Each side actually invokes exact L06-A complete-case frontier, which invokes pinned
original L06 missingness report, validates full domain and computes exact supports with
superset transform. Independent direct row scan counts each candidate subset's support
in each stratum: all required and included optional columns present and value is not null.
Absent and explicit null fail completeness; false, integer/real signed zeros, empty strings
are observed, not coerced. Row denominators remain separately identified on each side,
support vector order explicit literal stratum IDs; count deltas are not rates and different
denominators not normalized. Independent bounded pairwise dominance oracle checks every
actual feasible subset count, required support, every per-cardinality nondominated set
and exact global nondominated set with costs and supports. Per-cardinality: minimize cost,
maximize all stratum supports; global also maximize number of optional columns. Strict
improvement in at least one objective required, distinct exact ties retained.

Report actual original before/after frontier receipts with hashes; each of all 2^k subset
identities has old/new raw support vector, exact delta, unchanged optional cost, feasible
flags and per-cardinality/global nondominated flags. Separate retained/entered/exited
set transitions for overall feasible, global frontier, and each cardinality's feasible
and nondominated sets. A retained feasible subset need not be retained nondominated.
No assertion of actual best choice or row lineage.

Fixed fixture two strata, three candidate columns, same required field/cost/thresholds.
Feasible counts remain 4 each: gain {c},{b,c}, lose {a},{a,b}, retain {},{b}.
Global frontier changes 4→2: enter {c},{b,c}, exit {},{a},{b},{a,b}; no retained.
Every support delta comes from supplied rows, not paired row identities. Additional
fixture regression changes one stratum denominator and verifies exact separate row delta.
Empty strata with zero thresholds remain feasible, with positive thresholds no feasible
subsets. Zero optional columns and exact equal-objective ties exercised separately.

20 actual test methods / one fixed CLI fixture, 80 independent seeded snapshots with
direct row-count/support and pairwise dominance oracle checks, 256 subset work boundary,
row/input caps, typed present/absent/null and incompatible contract cases, permutation
and ties, preflight changed dependency refusal and disposable benign timestamp-valid
cache marker ignored. Four representative red tests before CLI existed; final suite
green, no full-project TDD claim. Controls not extra methods.

From clean extraction:
  sha256sum -c portable_lattice/l06/frontier-stability/SHA256SUMS
  python3 -B portable_lattice/l06/frontier-stability/test_stability.py
  python3 -I -B portable_lattice/l06/frontier-stability/frontier_stability.py < portable_lattice/l06/frontier-stability/example.json

Original exact source archive #124 commit 9f9b6accc21924cc862192601f10acd22c244013,
Git blob 03a2687a2c6ade4712daa81a9d3178509436773f SHA256
5e95ceadb6fe5781f5ea2fc2e10ee83aec6b0c09af7ed66c23b0220abab613c3.
Two exact literal source members listed in SOURCE_PINS; both bounded byte length + SHA-verified
before activation. Compile same verified outer frontier bytes; original frontier itself
only compiles its same verified literal sibling root bytes. No import search, caller-selected
code or bytecode cache, trusted CLI entrypoint/interpreter/stdlib/OS required (not a sandbox).
Original embedded exact copies only, no loose dependency overwrite, registry/native/merge/deploy.
