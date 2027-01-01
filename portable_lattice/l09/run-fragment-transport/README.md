# L09-V4-E — exact run-fragment transport

This is an offline ordinary-data consumer of actual L09-C and its
same-request original Q, distinct from L09-D's cross-partition cell
transport. Input is exactly {"ledger_request":<original C request>,
"ledger_stdout_sha256":<64 lowercase hex SHA256 of actual C canonical
stdout including LF>}. Q is re-executed on C's exact nested request/pin.
No caller-selected paths, code, provider, registry or deployment.
Eleven literal source identities are checked before loading runtime
dependencies, exact held buffers staged privately and literal fixed
CLIs run using the trusted installed interpreter/stdlib/OS. Not an OS
sandbox; requires private temporary writes.

Three independent inert typed tables are encoded and decoded by actual
L14; every decoded typed cell must equal the canonical original table.
No editable CSV or user-facing chart claim.

- fragments: band kind/ordinal, span ordinal, mask class, mode, original
  whole-run ordinal/start/end/duration, exact clipped start/end/duration.
  Ordinals are scoped by class and mode, NOT actual identity.
- band_thresholds: each explicit reporting window and complement, each
  forced/optional class and guaranteed/possible mode, every original
  threshold, explicit zero counts, exact known/unknown duration,
  nullable fraction numerator/denominator, fragment count and duration,
  distinct original run touch count, qualifying fragment count/duration,
  and qualifying whole-run touch count. Empty band remains explicit.
- global_thresholds: each class/mode/threshold, original count and
  duration, original threshold qualifying count and duration, and
  count of original runs clipped into multiple pieces. Never sum
  touch counts across bands or aggregate guaranteed and possible
  modes as if disjoint.

Independently reconstruct exact window and complement spans, clip
actual Q original intervals, verify C fragment order/extent/ordinal,
per-threshold counts, known/unknown denominators, full contiguous union
of all fragments reconstructs every original run exactly. The output
includes actual C/Q stdout digests and each actual L14 encode/decode
stdout digest plus typed table/transport manifest. These are
content-binding checks, not issuer authenticity.

Practical counterexample: original [0,4), reporting windows [0,2)
and [2,4), minimum threshold3. Both fragments fail threshold3 but
each band touches the same qualifying original; global original
qualifying count is one and duration4, not two. Another fixture:
original [0,5), windows [1,2), [3,4), complement three separate unit
fragments; complement touches one original. Empty band has explicit
zero counts and unavailable fraction; unknown capacity duration is
not known zero. Mathematical run geometry on caller-declared
coordinates only, not actual observation, load, capacity, outage,
allocation, dispatch or source completeness. No L03-E or L19 dependency.

Bounds: input 1057792 bytes incl LF, C request 1053696, actual C/Q
stdout <=1048576, original <=64 buckets/8 windows/8 distinct thresholds
and 512 original cell/run-bound, each typed table <=1000 rows and
2MiB canonical, output aggregate <=4MiB. Actual L14 stricter internal
bounds apply, no truncation or partial result; fail closed exit2 and
empty stdout on malformed, stale/changed/missing input or overbound.
All source dependencies exact; source-only runtime closure is eleven
pinned paths plus new run_transport.py. Source pins are descriptive
and never caller-controlled.

Run from clean package:
    P=portable_lattice/l09/run-fragment-transport
    sha256sum -c "$P/SHA256SUMS"
    python3 -B "$P/test_fragments.py"
    for n in split complement empty unknown; do
      python3 -I -B "$P/run_transport.py" < "$P/example-$n.json" | cmp - "$P/example-$n.expected.json"
    done

New tests: eight distinct methods with direct original-Q oracle,
independent span clip and typed-token decoding; eleven exact source
marker refusals, malformed/stale input, split/complement/unknown/empty.
Four exact fixed CLI matches. Existing dependency test counts not
recredited. Local-only reviewed scope, no public claim or source
publication yet; earlier L09-D and all source dependencies unchanged.
