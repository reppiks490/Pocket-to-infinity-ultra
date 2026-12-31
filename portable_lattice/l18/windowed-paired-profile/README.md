# L18-V3-G — exact clipped coordinate window profiles of paired declared support

Fixed synthetic offline diagnostic of mathematical coordinate support inside
explicit finite windows of a supplied paired-group model. F compares a fixed
target over the full declared finite hull; G gives a support-cardinality
profile and multiple explicit thresholds inside each clipped caller window.
Not a source truth, reliability/ranking, confidence, probability, duration,
unit conversion, group equivalence/independence, actual source exclusion,
measurement recommendation, dependency inference or action.

Input exactly {paired,paired_sha256,windows,thresholds}. paired original
L18-F request, pinned actual E two-version receipt and explicitly nominated
matched groups, paired_sha256 canonical ASCII sorted compact JSON full
actual F report SHA excluding LF. Recompute actual F/E/C/A original bounds
audits and verify exact full receipt; no supplied ledger/count accepted.
Window array 1..8, each exactly {label,lower,upper,lower_closed,upper_closed}:
literal nonblank original bounded label (unique), original finite decimal
strings (up to 32 integral/fractional digits, no exponents or rational
input syntax), explicit Boolean closure flags. Windows wholly within
actual finite common hull; lower<=upper; singleton only doubly closed.
Separate windows in caller order, overlapping windows independently reported
and **never pooled**. Threshold array 1..8 distinct canonical positive
decimal strings 1..64 (no JSON numbers), preserved caller order; threshold
above mapped pair count exact empty result not unavailable.

Rebuild each exact Fraction grid of all original F endpoints within window
plus explicit cut bounds. Include closed point atom only when within caller
closure; each adjacent open span separate. Independently recompute exact
active declared groups from original closed interval input and exact explicit
old/new pair membership at point midpoint. A newly introduced cut point
may lie inside an original open F span; identify its unique containing F
atom, exact pair vector/state counts, old/new group supports and unmatched
counts must match actual F. Do not infer group equivalence or pool sources.
At a coordinate support cardinality is number of explicitly mapped group
pairs whose old AND new group are represented at that coordinate. Unmatched
groups not counted.

Per window exact atom counts and coordinate width (Fraction reduced rational
string, literal measurement unit, not duration/likelihood), maximum paired
support, cardinality histogram for every integer support 0..mapped pair
count including zeros, point/open-span atom counts and coordinate width.
Regridded atom counts are window-specific and depend on explicit cut
boundaries, not count of underlying physical sources or independent samples.
Each requested threshold >=k returns maximal connected qualifying components,
correct lower/upper closure, exact point/open counts/width and isolated
singleton component count. Width zero can still represent a true closed
singleton. Independently check width, histogram and threshold conservation.
Empty threshold support exact [] rather than omitted. No outside finite
hull claims, no pooled overlapping windows.

Falsifier: matched group old [0,1], new [1,3], only paired support at x=1.
[0,1] vs [0,1) have coordinate width1, qualifying width0 on both, but closed
window includes singleton 1 and open upper excludes. Separate singleton
window [1,1] exactly qualifies. Second fixture exact clipped (1/4,7/4]
two matched groups, threshold1/2 same region width3/2, threshold3 empty.
No measurement recommendation.

Bounds inherited F/E/C/A same-context exact declared intervals,
<=64 sources/group pairs, <=511 original atoms, <=16384 listed group
memberships, <=32704 original pair incidences. New <=8 windows/8 thresholds,
<=513 regridded atoms/window, 4MiB raw/canonical input+output incl newline,
strict duplicate key/UTF8/non-numeric JSON. Invalid bounds, closure, digest,
caps, source/domain mismatch sanitized exit2/no stdout. Actual 511-atom
boundary and 32-digit cut tested. Six exact reviewed runtime length/SHA
preflight before any activation of held F bytes; F/E/C nested original
fixed loaders independently verify and compile checked source. Trusted
interpreter/stdlib/OS required, not hostile runtime/filesystem defense.
No arbitrary input-selected code, network, held L19 dependency, registry,
native or deployment. Minimal ZIP six literal reviewed original runtime
files plus own source/test/fixtures, no unrelated upstream trees.

10 new methods, 40 independent seeded exact Fraction direct support
histogram/threshold widths and exhaustive k-subset intersection union
region oracle cases (not production exponential enumeration), singleton,
open/closed cuts, 32-digit precision, 511 actual original atoms, max8/8
and refusals, six benign preactivation markers. 2 new fixed actual CLI
fixtures. Actual F/E/C/A invoked inside tests, no repeated upstream credit.
Claim #1 8257709625, exact #148 parent 9a6b8dd11d18fb14729f6cf9023cf54c335c4150.

Replay:
```sh
sha256sum -c portable_lattice/l18/windowed-paired-profile/SHA256SUMS
python -B portable_lattice/l18/windowed-paired-profile/test_window.py
for x in singleton clipped; do
 python -I -B portable_lattice/l18/windowed-paired-profile/window.py < "portable_lattice/l18/windowed-paired-profile/example.$x.json" | cmp - "portable_lattice/l18/windowed-paired-profile/example.$x.expected.json"
done
```
