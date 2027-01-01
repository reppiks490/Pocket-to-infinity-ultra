# L06-U — Panel–survey delivery reconciliation

Fixed synthetic offline typed handoff between actual L06-T and two actual
L10-O receipts. T reconciles supplied delivered flat rows to explicitly
observed roster members at a nominated panel wave; O independently
reconciles supplied survey dispositions with the analytic availability
and explicit caller scope. Neither describes the same denominator by
default. This consumer provides an exact linked intersection, without
inferring individual identity or recoding survey eligibility as panel
eligibility.

Input exactly {delivery,before_survey,after_survey,before_links,after_links}.
Each producer envelope is exactly {request,stdout_sha256}, with full
actual canonical sorted ASCII JSON stdout digest including LF. Actual T
runs once (both independent sides), actual O runs separately for each
side. Both O literal ordered eligibility arrays and domain must agree.
Both O analytic ordered selected columns equal the matching T quality
column names. Each link exactly {flat_row_ordinal,analytic_ordinal},
zero-based strict integer, covers all supplied T flat rows exactly once,
injective into O analytic rows and requires canonical parsed typed FULL
row byte equality (key order normalized, bool/int/real and signed real
zero distinct). O actual original explicit bijection maps analytic to
survey ordinal; no automatic pairing. Inputs may differ across snapshots.

Each linked row receives the actual O eligibility category, included or
disjoint outside-eligibility/outside-invitation scope, static disposition,
availability state and independently checked T typed joint conforming
flag. Sparse exact matrices omit zero cells; independent full O matrix
reconciliation checks all included and residual scopes and all explicit
eligibility ledgers; T exact per-pair D/Q/E/O counts and actual unreceived
observed count independently validated. O analytic rows not linked to T
remain separate survey-only residual, never assumed corresponding to
unreceived members. Per-pair and full cubes, total O conservation and
linked T conservation. Panel unknown (no selected-wave record), ineligible,
eligible and observed stay separate from static survey eligibility.

Two descriptive rates: linked included complete / all linked rows, and
linked included conforming complete / linked included complete. Raw
counts retained, exact Fraction ratio strings or null when denominator
zero, exact signed raw/rate changes when both rates defined. O report
matched/mismatched is separate, not a report acceptance decision; no
claim of source completeness, authenticity, privacy/anonymization,
population inference, actual identity, chronology, selection or authority.
No raw row, ID, value, field name, link or ordinal map emitted. Hashes
bind supplied evidence; may be guessable, synthetic non-sensitive use only.

Falsifier: same T delivered Q/D=1/2 and O complete/partial 1/1 both
all-observed. Explicit survey association swaps which complete record
links to integer-conforming rather than string row: linked conforming
complete 1 becomes 0, with original marginal counts unchanged. Other
controls cover disjoint residual scope and unreceived observed, no link
for survey-only rows, zero denominator, nonconforming present values,
typed mismatches and duplicate/missing links, order-independent link
declaration, matched versus mismatched report, actual256 records,
all exact preactivation dependency markers. Independent literal cube
oracle compares every sparse cell, raw support and conditional fraction.

Bounds: T max4MiB+24576, each O max3MiB+4096, combined cap sum+32768
raw/canonical; original caps max256 rows, T max8 paired strata, fixed
12 literal size/SHA reviewed dependency buffers staged before executing,
T deadline900s/O240s each, stdout up to256KiB each, output1MiB.
Parser rejects duplicate keys, invalid UTF8, nonfinite, integer -0,
integers outside safe exact range, real lexical over512 characters
(common stricter supported grammar). Invalid/stale source or link fails
closed exit2 without partial stdout. Trusted interpreter/OS/stdlib,
not hostile-host isolation. No live/private data/network/install/dispatch
or actual action, native/registry/merge/deploy.

Replay from archive root:
    P=portable_lattice/l06/panel-survey-delivery-reconciliation
    sha256sum -c "$P/SHA256SUMS"
    python3 -I -B "$P/test_reconcile.py" -v
    for n in swap residual empty typed; do
       python3 -I -B "$P/reconcile.py" < "$P/$n.json" | cmp - "$P/$n.expected.json"
    done

Exact T #124 be66e95cc9a999a167eea4472ff86c0f62796314, O #138
d5d67097a2b0b22477b998d2447d1559ad04426b; SOURCE_PINS maps all
individual immutable origins. Current observed main ea54866b97d8c657c2a02151a1267470e8d1e1e0,
lead dd65920d82ae0979d6dcf47527000641187def14. No upstream changes,
public claim or writes. Integration review remains separate.

R2 adds a distinct real selected-wave2, two-field joint-conformance test.
Only one of six delivered rows jointly conforms; missing versus null
remain separate availability categories, and boolean/integer differences
in either field refuse full-row association. A member observed only at
wave1 remains unknown at selected wave2 and actual T refuses a wave2
link to that member. Independent cube oracle now derives all declared
column types and absence/null states, not only the one-column examples.
The ten distinct methods include this new test; original four fixtures,
runtime code and original dependency bytes are unchanged.
