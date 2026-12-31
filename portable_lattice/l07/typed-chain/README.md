# L07-V3-A: fixed typed two-hop relational reachability

Ordinary synthetic/offline relational integrity. Distinct from L07 single-hop audit and
two-snapshot impact: child -> bridge identity -> terminal parent identity. No joined payload,
row mutation, cascading changes, external source validation, inferred identity or dispatch.

Input exactly children, bridges, parents, child_keys, bridge_keys, bridge_parent_keys,
parent_keys. Ordered composite key arrays: child_keys pairs positionally with bridge_keys;
bridge_parent_keys pairs positionally with parent_keys. Ordered lists independently validate
1..16 distinct field names and matching arity for each hop. Three arrays each max 256 flat
rows, max 64 fields per row, original portable scalar types (integer exact range ±(2^53−1),
finite binary64, boolean, string <=4096 characters without surrogates, null), field names
<=256 characters, 512 KiB raw payload. Duplicate JSON keys and malformed/over-cap data fail
closed: exit 2, static error, no stdout. Dependency mismatch has its own error.

Calls exact original L07 audit twice over the full supplied snapshots:
1. child (foreign key) -> bridge (identity)
2. bridge (parent foreign key) -> terminal parent (identity)
Every row is validated, including unreachable bridge rows and non-key payload fields.
Both hop ledgers retained. An independently implemented nested-loop oracle checks child and
parent statuses/counts and valid parent indices against both hash-based original receipts.
Each child trace reports first-hop status and bridge index only if valid. If the first hop is
ambiguous, orphan, absent or null, the terminal status is blocked_upstream; no bridge or
terminal index is emitted. When a unique bridge exists, terminal status is its exact
second-hop result, with a terminal index only if valid. No partial candidate selection when
duplicate bridge identities point to different (or even identical) targets; no row pairing.
Absent takes precedence over null as in original audit. Integers, floats, bools and strings
stay distinct; binary64 signs on zero preserved. Original indices identify rows within the
supplied snapshots only, not independent source authenticity. Empty inputs supported.

Exact fixture: five reachable terminal parents distinguished by int 1, bool true, real 1.0,
real -0.0 and real +0.0; two identical bridge key rows with distinct terminal targets
block one child; unique bridge to unknown terminal is orphan; other child rows orphan,
absent or null. Total 10 children, five resolved; terminal statuses valid 5, orphan 1,
blocked_upstream 4. In addition, an unreachable bridge's absent target key remains visible
in the second-hop ledger.

19 test methods, 100 deterministic small nested-loop oracle cases, exact CLI fixture;
controls are not extra methods. Covers differing duplicate bridge targets, duplicate terminal,
null/absent precedence, ordered composite swap, no joined payload, unreachable bridge status,
malformed rows/keys/number, row/byte cap, 256 boundary and pinned dependency tamper. Four
representative tests executed before implementation (missing CLI red); remaining suite plus
additional regression controls green. A disposable synthetic benign print-marker cache test failed under the original source-hash-then-import approach and passed after the same-byte activation correction; no full-project TDD claim.

Extract exact ZIP first:
  sha256sum -c portable_lattice/l07/typed-chain/SHA256SUMS
  python3 -B portable_lattice/l07/typed-chain/test_typed_chain.py
  python3 -I -B portable_lattice/l07/typed-chain/typed_chain.py < portable_lattice/l07/typed-chain/example.json

Exact dependency is original reviewed L07 foreign_key_audit.py from #123 historical commit
db6afb3e6136988f44ca00ed41395ed6f67e0f6a, blob fc6fa769b88e99ec56abb55683e0e599ffc0813f,
SHA256 38e610a730148306577e502015fc400eda5f2a4f2f3d9e866e4a22c81e3fbc17.
Read at most 65,537 bytes from the fixed literal sibling, require <=65,536 and exact SHA-256, then compile and execute that same in-memory verified copy in a fresh private module namespace. No second read, dependency import search, cached bytecode activation, user-selected path, or arbitrary execution. The verified source itself only has reviewed standard-library imports. Trusted entrypoint, Python interpreter and standard library are required; this is not a sandbox or guarantee against a compromised interpreter/entrypoint, filesystem or OS. Documented execution uses -I -B; test demonstrates -B alone did not prevent reading an existing timestamp-valid bytecode cache. Embedded exact source only, no loose dependency change proposed.
No native route, registry, MCP, production integration or deployment claim.
