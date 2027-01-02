# L07 V4-K — actual observed chain continuity

Synthetic ordinary relational audit, no inferred or hypothetical candidate. L07-B
holds the child table fixed; J works on explicitly blocked hypothetical candidates.
K accepts two actual supplied complete child/bridge/parent table sets, the same
fixed ordered two-hop lookup-key declaration, and separate caller-declared
ordered child, bridge, and terminal identity-key declarations. Actual A independently
recomputes both hops on each supplied side, including all flat records and
unreachable payloads; original FK and actual A source bytes pinned below.
K independently scans exact typed matches using nested loops and struct binary64
key tags and requires exact actual A trace and terminal-count agreement.

Input exactly before, after, child_keys, bridge_keys, bridge_parent_keys,
parent_keys, child_identity_keys, bridge_identity_keys, terminal_identity_keys.
Both sides exactly children, bridges, parents. Ordered key arrays are 1–16 unique
nonempty bounded string field names. Lookup arities match positionally between
child/bridge, bridge/parent; identity declarations need not match lookup fields.
All child identities **must be complete, non-null, unique** within each side;
same typed literal tuple is the only cross-snapshot pairing, not physical identity.
All raw scalar validation via actual A / FK; boolean, integer, finite binary64
real (including signed zero), and literal string remain distinct. No lexical
decimal-text preservation. Exact key typed tuples used in internal comparisons,
not hashes. Child union/shared/added/removed and status counts conserved.

For shared caller identities, joint histogram axes explicitly report:
bridge status before/after; terminal status before/after; child FK equality;
reached bridge identity equality; reached bridge outbound FK equality; reached
terminal identity equality. A child FK can compare even when the chain blocks,
but reached bridge fields only if actual A first-hop unique. A reached terminal
identity compares only if actual A terminal unique AND complete/non-null/unique
declared terminal identity in supplied side; analogous bridge identity check.
Absent, null, ambiguous identity or unreached mark equality unavailable, not
same, changed or actual zero. Actual reach status remains unchanged. Per-side
availability counts separately expose valid/absent/null/ambiguous/unreached
where present; omitted categories have zero only for that supplied side.
No raw identity, row, index or candidate value is echoed; histogram and receipt
digests only. Digests not external authentication or privacy guarantees.

Falsifier fixture: A shared child changes its FK and reached bridge identity
with same outbound FK and terminal identity; another holds child FK and bridge
identity stable but changes outbound FK and reached typed terminal from boolean
false to integer zero. Both still valid, so aggregate valid count alone misses
the distinction. Removed/added child identity separately counted. Second fixture
duplicates an actual bridge lookup key, so actual terminal blocked_upstream:
bridge identity, outbound FK and terminal identity all unavailable even if
duplicate candidates coincide. No inferred causation, physical row persistence,
actual join, maintenance recommendation, mutation, cascade or live data.

Bounds: raw/output <=1MiB, per-side canonical A input <=512KiB, A output <=4MiB
checked after capture, 256 rows/table, 64 scalar fields/row, names <=256,
strings <=4096 codepoints, safe signed integer range and finite binary64,
30s fixed literal A child process timeout. No arbitrary dispatch or caller path.
Literal 2 dependency reads bounded exact length/SHA before staging same bytes to
a private disposable tree and invoking only actual A -I -B. A itself verifies
FK same-byte before activation. Requires trusted interpreter, entrypoint, stdlib
and OS; not a hostile runtime sandbox. Pin mismatch/refusal exit2 no stdout.

Actual source closure #123 c906af54103165e3583b6d34a732613bbccf116c:
- foreign_key_audit.py 5004B Git fc6fa769b88e99ec56abb55683e0e599ffc0813f,
  SHA256 38e610a730148306577e502015fc400eda5f2a4f2f3d9e866e4a22c81e3fbc17
- typed-chain/typed_chain.py 5222B Git 24fcd22511f45f9df4d075584ebecb419bf6561d,
  SHA256 5a426c804f5c880bb1639dd5dc4667d3ddfb4229676ce3d33a21a14fadc4ecc9

From clean extracted ZIP root:
```sh
sha256sum -c portable_lattice/l07/observed-chain-continuity/SHA256SUMS
python -I -B portable_lattice/l07/observed-chain-continuity/test_observed_chain_continuity.py -v
P=portable_lattice/l07/observed-chain-continuity
python -I -B "$P/observed_chain_continuity.py" < "$P/binding-change.json" | cmp - "$P/binding-change.expected.json"
python -I -B "$P/observed_chain_continuity.py" < "$P/blocked.json" | cmp - "$P/blocked.expected.json"
```
9 distinct new methods, 24 seeded direct typed controls inside one method, two
fixed exact CLI fixtures. Specific preimplementation falsifier failed on missing
entrypoint; later full suite and fixed fixtures green; not full project TDD.
Claim #1 8272542260. No native route, lead admission, actual source authenticity,
installation or deployment proof.
