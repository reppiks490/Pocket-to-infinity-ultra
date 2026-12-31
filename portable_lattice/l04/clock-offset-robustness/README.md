# L04-V3-E — exact fixed clock-offset robustness

One caller-nominated entity and one allowed revision set, same declared
bitemporal surface, one explicitly fixed signed integer effective and
known clock translation. C answers one query on one rectangle; D compares
two entities at the same coordinates; E compares a single query's original
status and translated status only where both coordinates remain in the
same supplied domain. No inferred clock drift, unknown offset search,
tuning, recommendation, extrapolation, probability, provider truth,
chronology truth, actual authorization, routing or live operation.

Request exactly query_request (actual L04-V3-C input with original A
surface and surface digest, one entity and explicit allowed revision IDs),
query_receipt_sha256 (SHA256 of actual C canonical compact sorted
ASCII-escaped report without LF), effective_offset_seconds,
known_offset_seconds (signed JSON integers, exact bounds ±315537897599,
the complete supported Gregorian second span; booleans/refloats refused).
Actual C revalidates all supplied rows using actual A, recomputes caller
surface digest and allowed-set status/corner evidence; exact C receipt
pin mandatory. No caller cell tables or alternate source selection.
Both offsets are literal fixed translation, not assumed clock error.
No selected revision identities, entity ID, or raw payload in output.
Hashes are reproducibility, not privacy/authenticity.

Let original half-open window R=[es,ee)×[ks,ke), caller offset (de,dk).
Base coordinate p is compared to p+(de,dk) only on
R ∩ (R−offset). Integer arithmetic (seconds from original epoch) before
formatting timestamps; no overflow outside supported calendar, no
extrapolation. Explicit common_domain is this positive-area rectangle;
null when either common axis has no positive width. Outside-domain
unavailable area = original area minus common area. Original C status
receipts independently clipped in base coordinates, plus C status cells
translated by subtracting offset then clipped. Union translated cut axes
refined exactly, index-fill every positive rectangle once each side (no
gaps/overlap, no per-second expansion). Each status is allowed_selected,
disallowed_selected, no_selection; outside unavailable is not a fourth
faked status or no-selection.

Full 3×3 joint status areas conserve common domain; independent common
base/shifted clipped marginal areas reconcile each original status
total. base_outside_areas is original status over base points not in
common; shifted_outside_areas is original status over points not in
translated image of common (both same area, different placement).
These are withheld from comparison, not interpreted as translated selection.
Full original C areas checked and each outside margin nonnegative.
Exact area is effective seconds × known seconds, not a probability,
time likelihood, confidence or real event frequency.

Robust-allowed area is both allowed in common. Classification all only
for positive common area fully robust; none for positive common area
zero robust; partial otherwise. When common area zero, unavailable_zero_common_area,
null common rectangle, all comparison matrix counts zero, no witness/
component/cell, original areas still conserved in unavailable partition.
No vacuous all; all on common does not imply all on original outside domain.
Each nonempty pair class has earliest witness (known then effective)
in both base and actual translated coords. Robust-allowed components
are disjoint edge-neighbor groups of common cells, no diagonal adjacency,
no bounding box filling; exact area and earliest base witness, no claim
minimal geometry or real-world causal connectedness.

Fixture one-second effective axis, known five seconds, all revisions
effective0 at known0..4, known offset+1. Allowed timeline 01010 has
base/shifted clipped marginal2/2, joint0. Timeline 01100 has same positive
clipped marginals, joint1. Common area4, one outside unavailable unit in
both. Zero offset exact diagonal; negative offset transposes the positive
offset pair matrix (with corresponding translated common coordinates).
No inferred drift or probability.

Original A/C caps: original A1 MiB canonical,256 revisions,64 axes,
3969 atomic rectangles,250k atomic work,16,384 state entries,8 MiB
A/C report, original scalar/ID bounds; C256 allowable IDs,2048 refined
cells,2M corner lookup work. E outer strict UTF8/duplicate keys 2 MiB
raw,8 MiB output inclusive LF, ≤64 common cut boundaries per axis,
2048 refined cells, exact signed offset bounds. Positive common index
fills ≤2×2048 assigned cells, fail on overlapping cover, not grid seconds.
A/C input may be valid but shifted combined grid exceeds E's separate
cap: actual 2025 common cells pass/2209 refuse. Exact Python integers
may exceed JS safe integer, no JS parity. Invalid shape, stale digest,
offset/caps, dependency mismatch exit2 sanitized stderr/no partial output.

Exact dependencies from #84 D immutable remote source readback parent
139296639f1bc44f12dda2a77d7b9685df098ce1 ZIP SHA
dba144a3ee4dfbd197e799c6880ea2857a55b73e5c31155f1d0be92bb34b4a12;
same fixed C source #84 52442f997713223c06b6f8737b26987e42e3f24f original
ZIP SHA f3989d661f0764fff24c69d631322816518d7fa99a30b928372af27ee4881bb5.
C query_rectangle.py 8746B SHA
71051f17f885ab54e19f342b40c35cc4a03e4ec76462fda78fc469b2d3855d3d,
A surface.py 9269B SHA
1efcbdeea5b019387ef8bcda032c694b2d68bdde6e3109267483e61994864315,
root bitemporal.py 5147B SHA
aee211baa6714029fd29f1aa7c62335d99ccf89831cbafb8b08fec8e9095a3f0.
All three literal length/hash preflight before C exact-buffer activation;
C/A existing literal loaders recheck nested dependencies, no input-selected
source/cache. Trusted interpreter/stdlib/entrypoint/OS required; not
sandboxing. Exact unchanged dependencies embedded ZIP only.

Eight actual methods incl40 independent seeded dense integer-grid
direct latest-effective/known selector oracles, exact both statuses and
all 3×3 matrix/witness/component counts, zero/negative/positive offset,
outside zero, stale receipt, invalid bool and signed offset caps, extreme
Gregorian area>2^53 with offset near domain limit,2MiB/+1 raw,2025/2209
translated common cells, three benign dependency marker refusals and
two exact counterexample CLI fixtures. Representative red before CLI
existed (sanitized path strings only). No repeated upstream test credit.
Fresh:

    sha256sum -c SHA256SUMS
    P=portable_lattice/l04/clock-offset-robustness
    for n in disjoint overlap; do python3 -I -B "$P/offset_robustness.py" < "$P/example.$n.json" | cmp - "$P/example.$n.expected.json"; done
    (cd "$P" && python3 -B -m unittest -v test_offset.py)

Claim #1 8256534505 observed main a353303aa621969524b840c0998b0d26e821f20d.
No source truth, full-project suite, main/host/native adoption, registry
or deployment.
