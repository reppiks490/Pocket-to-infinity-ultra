# L18-V4-L — exact named-support window membership partition

Fixed offline synthetic mathematical support accounting, not actual
measurements, source truth, source ranking/removal, selection, allocation,
group equivalence or dependence inference, reliability, recommendation,
probabilities, source conversion, timing or operation. K verifies one
named interval; G independently reports anonymous paired-cardinality
windows and never pools; H partitions query masks across the finite hull.
This computes the exact distinct declared window membership masks of an
explicit base interval, and conserves support and gap for actual named
queries and their conjunction across unique mask regions. No source,
group or query labels or coordinate values echoed.

Exact input {base_request,base_stdout_sha256,windows}, unchanged actual K
request containing one explicit base interval and full original I/H
validated context. Window array 1..4 objects exactly
{interval,containment_stdout_sha256}: each interval is original K
{lower,upper,lower_closed,upper_closed}, bounded finite decimal string
(up to 32 integer +32 fractional digits, optional sign) and Boolean
closure flags, nonempty span or doubly-closed singleton. Each must be
a subset of the declared BASE as a set including closure, not silently
clipped to base. Same literal I context and stdout pin from base used for
every window; receipt SHA256 actual K canonical ASCII sorted compact
stdout INCLUDING LF. Overlapping or identical windows permitted and
remain separate caller ordinal bits; no ordering by source or selection.

Nine exact original reviewed runtime size/SHA pins all preflight before
any activation; stage same held bytes in private temp; fixed K CLI only,
-I -B, reduced environment, max five calls, timeout210s each. K's exact
I/H nested producers and original scope/limits unchanged. Independently
reconstruct original two supplied sides and exact source-to-declared-group
map, exact closed Fraction intervals and actual nominated pair conjunction.
Construct only exact base cuts from original endpoints and window bounds,
separate every included endpoint and every open adjacent span. For all
original hull endpoints/open midpoints independently check global named
coexistence. For base AND each actual K window, independently recompute
full nested named query + conjunction support and gap widths/topology,
hull status, availability, entire interval containment; every compared
field must equal actual K receipt. No use of caller-supplied ledger values.
Outside-hull coordinate geometry is tracked separately but never deemed
supported or false/gap. Exact outside or empty overlap with hull yields
null support/gap; a point at included hull boundary is in-hull even with
zero coordinate width. Trusted interpreter/stdlib/OS, not hostile sandbox.

Each base included point atom or open span has one exact window-membership
mask, bit i = within caller's window i, including mask0 (uncovered). Report
all 2^n masks incl unoccupied zero geometry, per mask exact base geometry,
in-hull and outside-hull geometry, query ordinal/anonymized conjunction
support/gap only for nonempty in-hull mask region. Per region exact reduced
Fraction coordinate width, maximal connected-component count, isolated
singleton count, and explicit included point/open-span atom counts. Atom
counts depend on this exact common refinement; component counts/topology
not summed across masks, since neighboring masks can connect. Unique
masked width and point/open counts conserve base; support+gap conserve
each in-hull mask; all selected mask width/point/open mass for each bit
and each named query equals direct corresponding window summary.
No double count of overlapping actual coordinates in unique masks; their
per-window projections intentionally report the same supported points
for all windows that declare them; no assignment or allocation chosen.
An empty in-hull mask is unavailable (null), not a known false named
query. Nonempty geometry with zero support has zero support stats and
nonempty gap stats even if width zero.

Falsifier exact all-nominated support singleton1 in base [0,2].
[0,1),[1,2] gives singleton only mask2; both closed touch gives mask3
(overlap counted once); both open at1 gives singleton mask0 uncovered.
All support width0 despite different topologies; summed width alone
cannot detect missed singleton. Positive width overlap and partial hull,
wholly outside unknown, base singleton, exact included hull touch and
actual 531-atom boundary (256 original endpoints + ten new base/window
cut endpoints, 266 points/265 open spans). Test-independent exact finite
interval union/intersection/difference algebra, not producer regrid.
Eight actual new methods, eight fixed CLI fixtures, 9 changed/missing
benign marker dependency gates (18 refusal cases), malformed/stale/subset
and wrapper wire cap. Initial missing entrypoint red; path-free red
summary only, raw local transcript not bundled. No repeated upstream
method credit. Fixed synthetic K requests originally bound with unchanged
previous K fixture helper; exact eight input/output bytes included, no
helper or archive needed to replay.

Bounds 1..4 windows, <=16 masks, <=8 named actual query labels, <=64
original claims per side, <=256 original unique endpoints, <=531 refined
atoms, <=5 actual K invocations. K input<=4196352, outer raw<=4MiB+8192,
output<=128KiB, bounded decimal arithmetic, numeric JSON tokens and
duplicates/invalid UTF8 refuse, invalid K pin or independent disagreement
sanitized exit2/no stdout. No network/install, source access, held
material, arbitrary dispatch, native registry/activation, merge/deploy.
No public claim or writes pending root review; all examples synthetic.

From clean extraction:
    P=portable_lattice/l18/named-window-partition
    sha256sum -c "$P/SHA256SUMS"
    python3 -B "$P/test_partition.py"
    for n in singleton-right singleton-overlap singleton-uncovered positive-overlap outside-only base-singleton precise-hull-touch max-grid; do
      python3 -I -B "$P/partition.py" < "$P/$n.json" | cmp - "$P/$n.expected.json"
    done

Exact source-only #148 parent876b684efc111e0b165d568d79183fe21b7f7352,
main490b62ca20893873bdd6953b433e6f7eadf3d0ab lead#244b27966f8.
Original K source and eight original exact reviewed runtime sources
embedded unchanged only, descriptive SOURCE_PINS metadata and literal
size/SHA gate. No separate dependency source edit or held lane.
