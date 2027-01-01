# L09-V4-D: reporting-window ledger → inert table

One exact, portable ordinary-data handoff of the L09-V4-C mathematical
reporting partition. Request is JSON containing exactly
`ledger_request` (the original full L09-C request) and
`ledger_stdout_sha256` (64 lowercase hex SHA256 of actual C canonical stdout
including LF). No arbitrary table or code input, no L03-D partial known
handoff overlap, no L19/chart or held dependency. This transfers only
cross-partition duration and declared-demand unit-time, not C's run-fragment
or whole-run touch/threshold counts.

Actual fixed reviewed C, actual fixed L14 root encode and actual fixed
L14 root decode are executed using eleven literal source-size/SHA
preflight checks before any dependency execution. All staged bytes are the
same checked buffers; subprocesses use fixed paths, reduced environment,
private temporary directory, Python isolated/no-bytecode flags and time
bounds. Trusted interpreter/stdlib/OS; this is not a hostile-code sandbox.
No external network, installation, credentials, new providers, scheduling,
activation, registry, merge, deployment or live data.

One table, 10 columns: band kind ("window" or "complement"), band ordinal
(0-based window, -1 complement), canonical compact JSON string of
half-open integer-offset spans (complement may contain several disjoint
spans), band's physical coordinate duration, mask class, capacity envelope
status, cell physical coordinate duration, exact decimal string of declared
demand unit-time, original explicit demand unit string, duration unit
"seconds". All four mask classes × four statuses per band including
all zero cells; zero-duration empty complement still 16 rows. Inert CSV
tokens are NOT ordinary human-editable CSV values. Unit label validated by
actual C→B→H against inherited nonempty <=128 UTF8-byte no control/
format/surrogate/line-separator contract. Decimal strings are exact
nonnegative integer text; no float conversion or loss beyond 2^53.

The adapter independently partitions supplied reporting windows, computes
grid hit classes (unique, duplicate, missing), declared capacity status and
weighted duration from original explicit integer intervals and supplied
timestamp coordinates. Verifies C's per-band mask/status cells combined
forced+optional as unique; that particular forced/optional split comes from
the already independently qualified actual C receipt, not inferred anew.
Separately integrates clipped declared weights to each band and entire
domain; all durations and exact demand conserve, including unknown capacity
and missing/duplicate mask. No inferred observation/actual load/capacity
or actual outage/dispatch. Missing point and unknown capacity are orthogonal.
Actual L14 encode manifest includes typed table and transport SHA256; actual
decode must exactly reconstruct canonical original typed rows. Returned
encode/decode stdout SHA256 (including LF), exact C stdout SHA and C request
canonical SHA (no LF), full inert transport and manifest, and conservation.
No issuer authenticity, observed real data, or verified receiving application.

Bounded by C input <=1053696, wrapper input <=1057792, output <=524288,
C inherited <=64 expected buckets/8 explicit windows, <=128 demand intervals
and <=64 capacity spans; at most 9 bands × 16 =144 rows; integer geometry,
unit-time nonnegative canonical decimal up to 32 digits. Actual L14 cap
1000 rows/64 cols; narrower fixed schema here. Strict duplicate JSON keys,
invalid UTF8, floating/-0 metadata, malformed window, stale receipt, changed
or missing dependency fail exit2 with no stdout. Valid empty/null-free
cross-partition including all zeros accepted. C's reviewed bounds enforced
before assembly, no dense production expansion.

Six fixtures include C's exact unknown/mixed, disjoint complement, empty;
large 64 × 31,622,400s declared weight 2,147,483,647 with non-ASCII unit;
two same total 4s/16 demand controls. Unknown-control first window has an
eligible unique mask but absent capacity, missing-control first window has
missing mask but known capacity. Distinct table digests despite identical
overall conserved totals. Tests directly decode actual L14 and independent
base64 token values, brute-force tiny range matchings and dense-second
independent oracle for complete cross cells, scenario with huge exact
decimal, malformed pins/bounds and all eleven altered/missing reviewed
runtime gates (marker never activated). Seven new methods, six fixture
byte comparisons; no dependency-suite recredit. C original fixture helper
used once to bind synthetic receipt inputs (unchanged prior source), all
six exact request bytes included so replay needs no helper.

Run from clean extracted package:
    P=portable_lattice/l09/window-ledger-transport
    sha256sum -c "$P/SHA256SUMS"
    python3 -B "$P/test_transport.py"
    for n in example-unknown example-complement example-empty example-large control-unknown control-missing; do
      python3 -I -B "$P/transport.py" < "$P/$n.json" | cmp - "$P/$n.expected.json"
    done

Local review lease: #125 a52a3b14f39bb776fcab312b4e83cd126ca3fc65;
L14 exact root from #141 ccd0d3af286ef7b3d81c995cc0f0e93bb701f258;
main 0359cc67963d70792794bb57d6944eaaf76f3589; lead #244974a16d0;
source pin metadata exact immutable dependencies, embedded original files
archive-only; no public writes pending root review.

Root review revision: the first test closure discovery used a broad
rglob, which incorrectly counted a harmless unrelated Python file in
a joined checkout (12 != 11, preserved test-joined-red.txt). Replaced
with eleven explicit literal paths checked against descriptive source
pin metadata, never enumerating neighboring code. Actual valid request
replayed in the isolated copied tree with a harmless neighboring file,
then each fixed dependency marker/missing check passed, and the full
seven-method suite passed in a joined synthetic tree with that extra
file (test-joined-green.txt). No change to actual transport implementation
or any fixture bytes; original pre-review candidate retained separately.
