# L16 V4-O R2 — multi-view custody and nested collection co-conformance

Fixed synthetic offline composition actual L15-G once, actual corrected
L16-N R2 separately for before and after. G already receives complete
caller-supplied raw sources; N receives only selected physical proof lines
and its own clipped windows. This consumer never reconstructs hidden
bytes, generates a proof, recovers data or accesses actual archives. It
does independently rehash exactly those complete sources already supplied
to G and binds each to the corresponding N root.

Input exactly {nested,before,after}, each {request,stdout_sha256}; nested is
unchanged G, before/after unchanged N R2 requests and actual canonical
compact sorted ASCII stdout SHA256 including LF. Require same explicit
minimum k and number of views across supplied comparison, but sources
may differ. Within G each before/after literal resume and selected
encoded document field agree across both G collection criteria.
Each N expected range exactly [0,total) of corresponding supplied G
nonempty source (empty source is outside N's qualified domain and refuses).
No identity/chronology across snapshots or view independence.

Eighteen immutable reviewed runtime source size and SHA pins (G + nine
dependencies, N + ten, three exact shared root/chunk/resume). All preflight
before activation; same held bytes staged privately and fixed actual G,
N/N executed -I -B, reduced environment, full actual receipt schema,
request and upstream bindings, canonical stdout, original no-claim flags.
No caller-selected program or input-controlled execution. Q original
monolithic quarantine activated only from same checked buffer. Independently
reassemble *supplied* G chunks exact canonical base64, offsets, lengths
and full source hash. Independently form physical LF inventory including
CRLF and final unterminated actual bytes, exact Q accepted/rejected and
reason, original D domain-separated leaf/pair/odd/root with 1-based
ordinal, offset, length, raw digest, status/reason, LF, ordered tree and
full header. Recompute literal root; every N disclosed whole metadata
and selected raw line must exactly match corresponding physical
occurrence, header source hash/counts/length and expected root.
Do not generate or modify proofs or infer hidden values.

For each N view classify only its own declared-window/partition clip:
accepted_verified, rejected_verified, within_window_unverified,
undeclared_gap. Exact supplied selected line bytes outside that partition
never earn support. Dense bounded per-byte classification over the already
provided source, independently reconstruct complete anonymous four-state
tuple histogram and exact N global/per-band support and union counts.
Each physical line full_k iff every physical byte verified in >=k views,
partial_k iff some but not all meet k, none_k iff no byte meets k.
Whole-line-view count histogram separately counts how many individual
views verify the ENTIRE line; full coordinate k need not be same k views.
Known below k and never verified remain separate. Rejected lines occupy
their own custody counters, no nested phantom documents.

Only G nominated encoded field of original Q accepted row decoded,
preserving wider unselected outer scalar grammar. Independent literal typed
nested array traversal with raw/object cardinality, met/not_met/withheld
rules exactly G. Anonymous per-custody joint 3x3 count matrices sum to
actual G exact accepted-doc matrix; rejected counts conserve actual G
and original Q. No cross-source matching or inferred schema.
Full-k both-met fraction = both met among full-k both-observed
accepted documents, null if denominator 0 or strict rejected policy;
observed counts retained even when withheld. G met means reached arrays
only, not missing branch conformance. Full-k is threshold coordinate
evidence, not external source completeness, actual privacy, identity,
authenticity or recovery. No raw rows, values, paths, ordinals, proof
metadata, root or individual hashes in output; only aggregate counts
and complete input/receipt SHA labels (synthetic non-sensitive scope).

Falsifier: four equal-length accepted documents, same G status matrix,
N star-centered one entirely co-met line versus one non-co-met line,
same N complete anonymous global support summary. Co-met at k changes
1 to 0. Partial final LF does not qualify whole CRLF physical line,
strict rejected source withholds rate, valid independent alternate root
same length refuses, coordinate support full k=2 with merely one view
fully covering line remains different. Independent test-only proof
construction and literal recursive typed oracle, direct dense own-clip
coverage and all eighteen valid-input tamper markers. Eight new
test methods, five exact positive CLI fixtures, existing producer
invocations are not new test credit. No external sources or writes.

Bounds: G complete source <=256KiB/256 physical lines, source nonempty,
each N 3–4 views fixed k, each N raw/canonical <=8MiB stricter than
original and practical combined max24MiB, G bound <=2*(2MiB+4096)+4096,
original N windows/clips/bands exact. Producer deadline1300s each,
stdout<=2MiB and final<=256KiB. All per-byte operations bounded by
explicit supplied source length/views. Outer strict UTF8, duplicates,
float/nonfinite/-0 metadata refusal, accepted selected nested grammar
exact portable safe integers and finite reals; no silent truncation.
Wrong shape/source/receipt/geometry/identity/pin refuses exit2 no stdout.
Trusted interpreter, OS and stdlib; not hostile-runtime isolation.
No actual data, provider, network, installs, arbitrary dispatch, native,
registry, merge or deployment.

Exact N #83 a679f6c624f8a43186a2613fdf48e6442bec31fa, G #147
3840a709517d08f9437ecc93a3eb94944504dca9, main observation
ea54866b97d8c657c2a02151a1267470e8d1e1e0. Existing lead admission priority
unchanged; exact immutable runtime closure SOURCE_PINS.
Replay from archive root:
    P=portable_lattice/l16/multiview-nested-co-conformance
    sha256sum -c "$P/SHA256SUMS"
    python -I -B "$P/test_co_conformance.py" -v
    for n in equal-marginals partial-crlf strict-rejected split-views four-views-unterminated; do
      python -I -B "$P/custody_co_conformance.py" < "$P/$n.json" | cmp - "$P/$n.expected.json"
    done

R2 coverage only: unchanged runtime, 18 exact dependencies and all four initial request/receipt fixtures preserved byte-for-byte. Additional independently constructed actual four-view/two-band source: three CRLF rows and one genuine final unterminated accepted physical line; full-k met/met and full-k met/withheld, partial-k withheld/met, none-k not_met/met. Missing nested collections remain withheld even full custody; partial LF, below-k-only third line and never-verified final LF of second line separate. Exact root and final-line LF flag checked against supplied bytes. Original R1 ZIP SHA256 2bc2bdcce43202523a85d4906cdf8ef8685fdec78d9c61559a39fadf65e74ac8 retained.
