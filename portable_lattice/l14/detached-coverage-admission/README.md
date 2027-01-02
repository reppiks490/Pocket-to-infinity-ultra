# L14 V4-J — explicit expected detached row coverage admission

Fixed receiver-side synthetic coverage contract over one to four actually
admitted H detached nominated-group proofs. H admits one group; I compares
two groups' relative ordinal relation; C/D derive new proofs. This checks
a separate explicit receiving coverage condition without generating any
proof or using original parent/residual/hidden tokens. No actual sharing,
source/root authentication, confidentiality, full source recovery, proof
union, automation or mutation.

Input {deliveries,expected_root,expected_ranges,coverage_mode,overlap_policy}.
Deliveries array1..4 exact {request,stdout_sha256}: original H request
and caller pin exact H canonical ASCII JSON stdout including final LF.
expected_root independently supplied literal lowercase 64-hex label
required to equal each actually verified nominated group root.
expected_ranges explicit nonempty canonical sorted/coalesced half-open
absolute original ordinal ranges, max16 (0<=start<end<=original n).
coverage_mode exact requires same verified ordinal set, at_least permits
extra verified ordinal(s). overlap_policy forbid requires every verified
ordinal received only once; allow counts redundant occurrences but never
credits extra coverage. Receipt repetitions allowed and counted by exact
canonical delivery envelope equality (H counts-only stdout may coincide
for different groups; not sufficient for duplicate detection). Different
same-root groups need not have same parent membership metadata, because
only nominated supplied selected rows verified.

Four literal original reviewed runtime sources preflight exact byte
size/SHA before staging same checked bytes privately and actual fixed
H -I -B CLI with reduced environment. G exact source test-only (pinned
before use in synthetic fixture generation), not runtime. Actual H
structural checks remain claims about unselected parent/union/other-group
membership, never reverified here. Independently reconstruct only
supplied selected group original A binary header/leaf absolute ordinal/
pair or odd path and root; verify common row and column count and exact
original header token bytes. Every common checked node coordinate digest
must match; any repeated selected absolute ordinal must have exact token
array bytes. Never descend into a hidden sibling; no new proof derived.
Original equal row contents at different ordinals remain distinct.
Counts only, no root, header, token, row ordinal, label or proof echoed.
Request digest not privacy guarantee; synthetic only.

Output exact received occurrences vs distinct verified ordinals;
expected∩verified, missing expected, extra verified, other original
rows not verified; overlap ordinal count and duplicate row occurrence
count, exact repeated canonical delivery count and multiplicity histogram.
Exact conservation and explicit mismatch reasons.
Valid same-root membership but wrong coverage/overlap contract returns
satisfied=false (not an invalid proof). Invalid pin/root/header/token/
conflicting checked node or malformed request fails closed exit2 no
stdout. Empty expected ranges explicitly refused; no claim empty source.

Falsifier four repeated equal inert typed rows, expected 0/1/2. Three
one-row groups 0/1/2 satisfy. Three received occurrences 0/0/3 have two
missing expected ordinals, one extra verified, one redundant occurrence;
not coverage despite equal row tokens/count. At-least with explicitly
permitted extra and overlap passes; exact coverage with overlap forbidden
fails despite all expected ordinals present. Entire repeated delivery
does not increase verified distinct count. Independent 8 seeded synthetic
ordinal-set/multiplicity comparisons, actual 1000-row/four-delivery
boundary, no-G runtime test, four changed/missing runtime dependency
controls, wrong root/token, duplicate wire and cap refusal. Nine new
actual methods and four exact CLI fixtures; first missing-entrypoint red,
later additional controls after initial implementation. No upstream
method recredit.

Inherited H/B/A/inert 1000 rows/64 cols,16 ranges/320 sibling records per
group, each H request <=1MiB, outer <=4MiB+2048 raw and canonical,
output <=256KiB, each fixed H deadline45s. Strict UTF8/duplicate keys,
noninteger numeric metadata/-0 refusal. Trusted runtime/OS/stdlib not
hostile-host sandbox. No real data, clipboard/file sharing, arbitrary
dispatch/provider/install, registry/native/merge/deploy. Exact #141
2bd0be50e8d294a90965aeb668d11d58f8f6aa4f, observed main
d3383982a664684168e8a854f553d3958859be22. Local review only, prior lead
admission separate, original source dependencies embedded unchanged.
