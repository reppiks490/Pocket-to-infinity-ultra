# L07 V4-M — explicit reference scope continuity

Fixed synthetic offline consumer of actual L07-L terminal cohort continuity.
Global actual K status/identity equality and L fan-in/co-membership totals do
not determine whether a caller's specifically nominated declared bridge and
terminal identities remain jointly reached by the same explicitly supplied
child. No inferred identity or membership, actual persistence, ranking,
selection, remap, cascade, join, causal explanation or recommendation.

Input exactly {cohort_request,cohort_stdout_sha256,bridge_scope,terminal_scope}.
Original L request and its exact actual compact canonical ASCII stdout hash
including LF; L itself binds actual K/A/FK. Each caller scope 1..16 distinct
complete non-null typed literal identity tuples, arity equals the corresponding
explicit ordered K bridge/terminal identity key array. Literal boolean,
safe signed integer, finite binary64 real including signed zero and bounded
string types distinguished; no normalization or fallback to lookup keys.
Scope references need not exist in supplied snapshots; no existence inferred.
Four fixed literal runtime sources exact lengths/SHA before activation, private
staged same bytes, fixed actual L CLI -I -B, reduced environment, timeout150s.
Trusted interpreter/OS/stdlib/workspace parents; not hostile sandbox.

Independent two-hop nested literal typed-key lookup and identity uniqueness
over full supplied side rows, no candidate promotion. Reconcile actual L
roster, side terminal availability/fan-in, shared comparability, comparable
terminal equality, pair denominator and four pair counts, split/merge and
classification. Bridge identity can be unavailable even when actual terminal
is valid uniquely reached; terminal identity can be unavailable despite
bridge valid; no implicit inference. For each explicit shared typed child ID
four scope states bridge-before/terminal-before/bridge-after/terminal-after:
IN (qualified exact matching literal), OUT (qualified declared identity not
in scope), UNAVAILABLE (actual unique row not reached or identity incomplete/
nonunique). Atomic 3^4 ≤81 anonymous patterns, exact shared conservation,
whole-side, shared side and removed/added margins. Joint in only both IN;
joint out only both available with at least one OUT; any unavailable remains
joint unavailable **even if other axis is known OUT**. Shared transition
matrix retained/gained/lost/outside-both/membership-unavailable plus explicit
margins with independent per-child conservation. No raw IDs/keys/rows/paths
in result, input+receipt digests only; hashes not privacy/authentication.
Scope cardinalities are counts of caller literals, not inferred entities.

Preregistered falsifier four explicitly supplied child/bridge/terminal
identities initially distinct. Swap terminals a/b versus c/d; actual K
shared histogram two changed/two stable, L singleton fan-in and six unordered
pairs neither same in both. Explicit bridge a and terminal a scope: first
loses one jointly in scope, alternate retains one. Third fixture bridge
identity null while terminal OUT still yields joint unavailable, not loss.
Added/removed and blocked chain separately tested, typed composite
False/int0/real ±0, invalid scopes/duplicate/wrong arity/stale pin/wire,
five seeded independent direct source lookup controls, 256 actual rows and
four disposable tampered-source refusal checks. 8 distinct candidate methods,
3 exact CLI fixtures, test-first missing entrypoint red then full suite green.
No repeated upstream credit.

Bounds: outer raw/canonical ≤1MiB+65536, L input ≤1MiB+4096, L and outer
output ≤1MiB; original K, A and FK bounds (≤256 rows/table, ≤64 scalar
fields, 1..16 key arity, bounded portable scalar types) inherited. ≤16
tuples each scope; 81 patterns maximum. Strict UTF8, duplicate JSON keys,
nonfinite or malformed input/stale pin static exit2 and no stdout.
Synthetic safe input only, no live data/provider, registry/native/host,
spending, deployment, integration or merge.

Original exact L/K/A/FK pins #123 b47a49e44d7b43c2cd77d44eca4a0a0e041aed7c;
literal SHA/length in implementation and manifest; dependencies archive-only.
Local preregistered candidate awaiting independent review, no public claim.

From clean extraction root:
    P=portable_lattice/l07/reference-scope-continuity
    sha256sum -c "$P/SHA256SUMS"
    python3 -I -B "$P/test_scope_continuity.py" -v
    for n in scope-lost scope-retained unavailable-out; do
      python3 -I -B "$P/scope_continuity.py" < "$P/$n.json" | cmp - "$P/$n.expected.json"
    done
