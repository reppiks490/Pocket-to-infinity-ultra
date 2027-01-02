# L07 V4 local candidate — shared-terminal count profile

An exact, synthetic, offline count-only post-diagnostic on actual G and
F. Full group cardinality feasibility is not the same as its number of
possibilities using terminals shared among nominated child candidate sets.
Caller explicitly supplies `feasibility_request` (actual G request),
`g_stdout_sha256` (actual canonical G CLI output including LF),
`minimum_shared`, `maximum_shared` (integers 0..n, inclusive range).
G embeds the exact original F request and actual F stdout SHA. Actual G
and F independently recomputed from identical reviewed eight-source
closure; no fabricated receipt. F qualification and G total must agree.
No source choice, actual selection, repair, join, inference or mutation.

Each terminal identity counts shared iff membership in at least two
candidate sets of the **full nominated group**, even when analysing
a smaller child subset. Typed identity equality is original F boundary;
same terminal value is not inferred from text, position or different
types. Full group only 3/4 explicitly qualified children. For each
subset's hypothetical distinct terminal mappings, profile bins index
the number of chosen shared terminal identities. Counts count all
distinct assignments without listing, selecting or ranking any.
Grouped falling factorial DP by occupied terminal membership mask and
covered-child subset plus share count; independently expand anonymous
terminal multiplicities and permit each at most one child axis. Require
full equality and exact sums to every original G subset total. Return
per-subset/full counts in requested interval versus outside, no suggested
assignment. The interval is literal same inclusive count range for all
subsets; too-small subsets naturally have zero qualifying possibilities.
Empty subset convention one assignment with zero shared count.
Retain original blocked actual status; if original F/G withholds,
withhold both snapshots entirely, no zero imputation. A compared
infeasible model has real count zero, not unknown or missing.

Independent falsifier: prior candidate sets {1},{2},{3}; after
{1,2},{2},{3}, with separately repeated bridge paths retaining original
blocked qualification. Both have exactly one distinct mapping, but
the sole hypothetical mapping uses zero shared terminals before,
one after; explicit range [0,0] has counts1 vs0. Independent direct
Cartesian sets oracle on four seeded 3/4-child pairs, full 256 shared
terminal cap 256*255*254*253, actual withheld, infeasible zero and
positive case, strict raw/canonical grammar, stale receipt/caps,
no raw identity echo, 8 benign dependency marker refusal checks.
9 new methods, two fixed CLI fixtures; no repeated upstream method credit.

Bounds: raw/canonical <=1MiB+2048, nested G <=1MiB+1024, original F
limits preserved including 256 terminal identities and 4096 bridge/8192
terminal incidences; at most 16 subsets times 5 bins, finite bounded
integer counts. Strict duplicate keys/UTF8/nonfinite, invalid type/range,
wrong receipt or source pin refuses exit2/no stdout, sanitized stderr.
All literal eight source sizes/SHA pins preflight before activation;
only same checked bytes staged privately, actual fixed two Python
-I -B calls under reduced environment; nested fixed G/F source gates.
Trusted interpreter/OS/stdlib, no arbitrary source/dispatch/network/
providers/install or hostile-host sandbox claim. Synthetic only, no
security credentials, actual relationship resolution, source truth,
probability, recommendations, population or native/registry/deployment.

Source-only local candidate under L07 lane, exact source PR #123
4a2aac0ad218f49db96cb1ca5ed93835c0856e96; main observed
8eccbf8accd75897d6ab3f2a793e264984e1e885. Existing G source ZIP
SHA256 225a2acb439441e67da5d716aaa348e24332899e8e572b56d410c792742d7b98.
No public write or claim performed in this local work.

Replay from exact extracted root:
    P=portable_lattice/l07/shared-terminal-count-profile
    sha256sum -c "$P/SHA256SUMS"
    python -B "$P/test_profile.py"
    for x in example example.withheld; do
      python -I -B "$P/profile.py" < "$P/$x.json" | cmp - "$P/$x.expected.json"
    done
