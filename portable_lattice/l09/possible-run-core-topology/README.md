# L09-V4-G — possible-envelope run core topology

Offline ordinary-data diagnostic for an actual previously qualified
L09-E run-fragment transport, using its same exact nested L09-Q original
mathematical runs and actual L14 fragment-table decode. Input exactly
transport_request (the full original E request), transport_stdout_sha256
(actual canonical E stdout SHA256 including LF). Twelve literal source
size/SHA checks hold exact buffers before activation; fixed actual E,
same Q and actual L14 decode re-executed from private staged exact bytes
in reduced environment. E itself validates C and actual L14 transport.
No caller-selected paths, arbitrary dispatch or provider/load measurement.
Trusted installed interpreter/stdlib/OS, not a hostile-code sandbox.

For each forced/optional mask class separately, every original
guaranteed G run must lie wholly within exactly one same-class possible
envelope P run. Reconstruct original runs and exact E typed fragment
table independently across reporting windows and disjoint complement.
Direct elementary cells from UTC grid, explicit unique-hit points,
supplied weighted demand and known capacity bounds verify exact
combined G/P coverage; unique-only required, unknown gaps, missing
and duplicate points and distinct classes never crossed. No capacity
inference in unknown spans. No dense-second production expansion.

Partition each P run in order into guaranteed cores, possible-only
leading/trailing extensions, interior possible-only bridge between
adjacent distinct G cores, or coreless possible-only P run. Explicit
half-open offsets/durations, original possible and guaranteed ordinals
scoped by class within same exact Q; not real event identity.
Every piece independently clipped into ordered reporting window
and complement spans; exact duration conservation for each piece,
G/P totals and all five segment kinds. Report unknown/known coordinate
duration of each supplied reporting band separately. An interior
bridge is a mathematical possible-only gap inside one P run, never
assertion of realized simultaneous capacity choice, actual event or
recovery. Mode nesting is envelope arithmetic, not actual overload,
allocation, dispatch, optimization, source authenticity or observation.

Counterexample: same G total2/count2 and P total4/count1.
G=[0,1),[2,3), P=[0,4) gives interior bridge1 and tail1;
G=[0,1),[3,4), P=[0,4) gives bridge2 and tail0.
Same aggregate durations/counts hide distinct core topology. Another
fixture has coreless [0,2), unknown [2,3), separate P [3,5) with leading
extension+core. Unknown is not a bridge; empty valid domain returns
zero totals/no runs. Mixed mask fixture forced at 0 and5, optional at
1 and3, missing2 and duplicate4 excluded even though declared overload
everywhere; no bridging class/missing/duplicate barriers. Reporting
clipping exposes same original piece's multiple spans, not new cores.

Caps inherited <=64 expected buckets, 8 reporting windows, 512 cells,
512 original runs per class/mode, transport request <=1057792 bytes,
wrapper raw input <=1061888, actual E stdout <=4MiB, Q <=1MiB,
actual L14 decoded table <=2MiB. At most4096 segment+reporting-fragment
rows, output <=4MiB, fail closed no truncation/partial output.
Malformed duplicate keys, nonfinite/float/-0 metadata, stale pins,
incompatible or malformed actual source receipts exit2 empty stdout.
Missing/changed source yields exact DEPENDENCY_MISMATCH. Requires
private temporary writes.

From clean extract:
    P=portable_lattice/l09/possible-run-core-topology
    sha256sum -c "$P/SHA256SUMS"
    python3 -B "$P/test_topology.py"
    for n in bridge-tail bridge-long unknown-coreless mask-barriers empty; do
      python3 -I -B "$P/topology.py" < "$P/example-$n.json" | cmp - "$P/example-$n.expected.json"
    done

Seven new methods include direct actual Q dense tiny oracle,
independent typed E fragment equality, equal-aggregate bridge shift,
coreless/unknown, mixed-class/missing/duplicate, empty, stale/malformed
pins and 12 same-size source-marker refusals. Five exact fixed CLI
fixtures originally bound using prior reviewed immutable C helper;
complete requests stored, helper not needed for replay. No existing
dependency suite credit. Locally preregistered scope only, no held
L03-E or L19, no public claim or source publication before review.
