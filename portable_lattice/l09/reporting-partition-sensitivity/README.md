# L09-V4-F — reporting-partition sensitivity

An offline source-portable consumer compares two explicit reporting
partitions of the SAME mathematical range-qualified original runs.
The exact input has four fields:
before_ledger_request, before_stdout_sha256,
after_ledger_request, after_stdout_sha256. Each request is the
original complete L09-C request, pins are actual C stdout SHA256
including LF. The two canonical qualified_request values and
qualified_stdout_sha256 must be byte-identical before dependency
activation. Only the reporting windows may differ. Same original Q
run ordinal is a mathematical identity within this fixed request,
never inferred actual identity across snapshots.

Ten literal source length/SHA identities checked into held buffers
before any dependency activation; private same-byte staging, literal
actual C twice and Q once, reduced environment, trusted available
Python/stdlib/OS, not a hostile-code sandbox. No caller-selected
paths, terminal dispatch, external services, registry or deployment.

Independently reconstruct disjoint windows and their exact
complement and clip every actual Q run into each band. Verify every
original fragment extent, ordinal and duration against C; verify
every band threshold count, qualifying seconds, distinct whole-run
touch, known/unknown mask denominator, full union reconstruction
of all original intervals, original threshold and cross-partition
proof. Independent schedule intersection also checks per-band
known vs unknown coordinate duration for whole grid domain.
No unknown filled with zero. No inferred actual observation,
load, capacity, overload episode, allocation or source authenticity.

For each forced/optional mask class and guaranteed/possible mode
and threshold (separate modes, never pooled), include per-original
ordinal/start/end/duration, unchanged original qualification,
before/after metrics and signed delta for all fragments, reporting
windows only and complement only. Counts include fragment count,
fragment seconds, qualifying fragment count/seconds, whole-run
touch and any qualifying fragment status. Per-group sums and four
transition counts (both, before_only, after_only, neither) are
reported for each scope. A whole-run touch is deduplicated within
each scope and MUST NOT be summed across windows/complement or
modes. Coordinate durations, not measured times.

Counterexamples:
- Original run [0,4), threshold3: [0,4) qualifies one fragment;
  windows [0,2),[2,4) produce none. Original qualification unchanged.
- Two original runs [0,4),[5,9), with unknown-capacity [4,5).
  Before windows [0,2),[2,4),[5,9); after [0,4),[5,7),[7,9).
  Each side has one qualifying fragment, duration4, but opposite
  original-run threshold-loss/gain, original count2 unchanged.
- Disjoint complement [0,1),[2,3),[4,5) remains three fragments of
  one original run, never one merged fragment. Empty valid domain
  has explicit zero groups and no run rows.

Bounds: two complete C requests each <=1053696 bytes, wrapper
raw/canonical input <=2107392 (own narrower total cap incl metadata),
C/Q stdout <=1048576, inherited <=64 buckets/8 windows/8 thresholds,
<=512 original runs per mode, at most4096 run-threshold rows total,
output <=4MiB. No partial result or truncation on overbound.
Malformed duplicate keys, nonfinite/floats/-0 metadata, stale C
pins or differing Q request/pin fail closed exit2 empty stdout;
missing/changed source preflight separate DEPENDENCY_MISMATCH.
Requires private temporary writes.

From clean source package:
    P=portable_lattice/l09/reporting-partition-sensitivity
    sha256sum -c "$P/SHA256SUMS"
    python3 -B "$P/test_sensitivity.py"
    for n in split opposite complement empty; do
      python3 -I -B "$P/sensitivity.py" < "$P/example-$n.json" | cmp - "$P/example-$n.expected.json"
    done

Eight test methods include actual same-Q direct comparison and an
independent dense tiny integer clipping oracle, reversal/equal
partitions, opposite equal-totals, unknown gap, disjoint complement,
empty, exact ten source-marker refusals and malformed/stale bindings.
Four exact fixed CLI fixtures. Fixture requests originally bound
using prior reviewed immutable C fixture helper, then stored
complete; replay needs no helper. No dependency suite credit.
Local preregistration only, not public claim. No L03-E or L19.
