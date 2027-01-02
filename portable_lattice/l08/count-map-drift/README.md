# L08 V4-D — exact supplied-count / map version drift

Fixed ordinary synthetic descriptive arithmetic over two caller-supplied
complete typed source count vectors and two explicitly validated map
versions. V3-A compares map relocation with one fixed supplied vector;
V4-C compares two equal-total proposals within the same validated domain,
separately under each map. V4-D compares the endpoint from earlier counts
under earlier map to later counts under later map, including both fixed
count/map intermediate cross-projections and exact interaction. No
causality, inferred intermediate observation, latent mass, source truth,
individual/record allocation, inferred mapping, automatic remap,
recommendation, or actual change is established.

Input exact {earlier,later}, each {request,stdout_sha256}. Each request
unchanged V3-A exact input, caller pin actual A compact sorted ASCII
stdout SHA256 including LF. Same **literal** canonical supplied ordered
source/target vocab arrays, before/after version strings, cardinality,
all edges arrays; only independently supplied counts arrays may differ.
No assumed category correspondence or semantic reorder, no map
alignment from alias/content. One explicit nonnegative integer count for
every typed source including zero; no omitted coordinate, duplicate,
unknown, null, Boolean or real count. Two distinct full selected maps
validated by actual A/root; preflight original literal two source files
exact size/SHA before same checked buffers privately staged and actual
fixed A -I -B CLI twice. Each actual A independently validates both
versions and produces original receipt pins. Actual A target totals,
all source moves, stable/moved mass, structural collisions/splits/
mergers, matrix/marginal conservation independently rederived from
literal typed mappings and supplied counts. Original root audit hashes
must agree across both A receipts, exact A full stdout pin checked.

Per zero-based anonymous target ordinal in literal caller target_vocab
order, denote E0 = earlier counts/earlier map, E1 = earlier counts/later
map, L0 = later counts/earlier map, L1 = later counts/later map. Actual
earlier/later endpoint difference L1-E0. Cross-projections E1 and L0
are supplied-vector/map arithmetic, not observed intermediate states.
Exact equations:
- count effect under earlier map L0-E0, under later map L1-E1;
- map effect on earlier counts E1-E0, on later counts L1-L0;
- net equals either order: (L0-E0)+(L1-L0) =
  (E1-E0)+(L1-E1);
- interaction = difference of count effects (later map minus earlier
  map), equivalently difference of map effects (later counts minus
  earlier counts);
- descriptive symmetric count effect = half sum of count effects,
  symmetric map effect = half sum of map effects. These exact rational
  strings sum to net. No causal mechanism or order preference implied.
- total source net equals summed target net and either count effect;
  each map effect and interaction sum zero, symmetric count/map
  totals conserve, even unequal supplied total counts.

Output target ordinal, four aggregate counts, signed effect values and
exact reduced Fraction symmetric strings, earlier/later total mass and
digest/explicit limit labels only; no actual source counts vector,
raw category/target labels, record identities or assignments. Exact
Python integer; aggregate can exceed binary64 exact integer range,
downstream JSON must preserve integer precision. Anonymous ordinal is
defined by caller input order and can be linked by caller to supplied
target; not a privacy guarantee. Synthetic only.

Falsifier map v1 a→x,b→y, v2 a→y,b→x, earlier counts1,0, later
0,1: same endpoint x1,y0 but opposite ordered count/map effects and
interaction +2/-2. Separate earlier 1,0→later0,0 yields symmetric
count -1/2 each, map -1/2,+1/2; swapping both count and map sides
reverses endpoint/symmetric effects and preserves the interaction.
Stable count or stable map and all-zero conditions separately verified.
Typed False/0/0.0/"0" distinct; exact masses above 2^53. Sign-zero
policy: refuse negative real zero in wrapper (later family policy),
original root V3-A normalizes it and earlier native transport lexical
discrepancy remains owned elsewhere. Root lexical 620-character
numeric-token cap preserved, no gateway fix or parity claim. Finite
binary64 typed real identity, no implicit alias normalization beyond
literal typed grammar.

Eight actual new methods, 12 seeded independent direct preimage
controls, actual 256 source/target categories, unequal total,
half-integer and reversal, zero/stable cases, large integer, malformed/
stale/changed literal spec and signed-real-zero/623-character refusal,
2 valid-input benign source marker gates. Three exact fixed CLI
fixtures. First targeted missing-entrypoint failure before code.
Initial unilateral reorder refusal test incorrectly shared nested list
between test-side objects; corrected fixture by explicit deep copy, no
production behavior changed; both genuine unilateral reorder controls
then refused. No repeated upstream method credit.

Bounds original A≤256 categories/2048 edges, each count≤2^63−1,
each A≤1MiB canonical, wrapper raw/canonical≤2MiB+4096, producer
stdout≤2MiB+1, output≤1MiB. Strict UTF8, duplicate keys, original
620-character numeric tokens, nonfinite refusal; malformed/stale or pin
mismatch exit2 sanitized stderr/no partial output. Fixed 60s A deadline
each. Trusted Python/stdlib/OS & workspace parents, not hostile
sandbox. No external provider, credential, actual data, arbitrary
source/entrypoint dispatch, install, registry, gateway/native activation,
merge/deploy or live change.

Exact #122 parent004ccd6d2432e16bfb99a10bcc4acb51932e9eeb, main
88fdfff24986585802eec985b99a2d196734fbea, #244 lead4b71fb5a20c81ab37a21a6c88d3233c83f1521cf;
claim #1 8272569209. Original V3-A version_mass.py blob
e238c9ca7020b380a2486fe84739aa1269c450d2 and root crosswalk.py blob
a056da58b33ca8ba78f856244b30877be5b51a52, exact immutable loose remote
readbacks independently byte matched to reviewed original. Two original
runtime files embedded unchanged only, no root or other lane edits.
Local preregistered candidate pending publication review.

From extraction root:
    P=portable_lattice/l08/count-map-drift
    sha256sum -c "$P/SHA256SUMS"
    python -B "$P/test_drift.py"
    for n in endpoint-cancel half-effect typed-large; do
      python -I -B "$P/count_map_drift.py" < "$P/$n.json" | cmp - "$P/$n.expected.json"
    done
