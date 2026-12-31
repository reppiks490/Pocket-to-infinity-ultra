# L13-V3-C — exact named violation co-occurrence and residual diagnosis

Fixed synthetic offline consumer of actual L13-V3-A scalar contract evidence.
Unlike A's per-field reason totals, V3-B's old/new contract transition, L06
missingness co-occurrence, L15 nested eligible-parent joint support and
L02 hypothetical constraint feasibility, this partitions accepted physical
JSONL rows under ONE explicit supplied contract by their named issue sets,
including whether unselected issues also occur. No causal diagnosis, source
truth, predicted validity, remediation decisions, inferred schema, migration,
repair, generic rules/expressions, or arbitrary dispatch.

Input exact object fields source_base64 (original A canonical standard padded
base64), source_sha256 (raw original bytes), accepted_sha256 (actual original
L16 accepted canonical JSON array containing parsed records and physical
ordinal/hash), contract (original A fixed scalar declaration and unknown-field
policy), receipt_sha256 (actual entire canonical A receipt), rules. All
canonical object digests use UTF-8 sorted compact JSON with no final LF, no
nonfinite numbers. Actual pinned A is recomputed and all supplied digest pins
must match; actual L16 independently reclassifies exact original bytes.
No external provided count table is accepted. No silent drop of accepted
records outside inherited A/L01/L06 domains.

Rules array 1 through 8 exact objects {name,field,reason,observed_kind}.
Names and fields nonblank, up to 128 UTF8 bytes, no Unicode Cc/Cf/Cs/Zl/Zp
(control/format/surrogate/line/paragraph separators), exact literal spelling,
unique name and unique (field,reason,kind) tuple. Field labels in raw accepted
unknown data outside this narrower named rule label scope remain residual
issues, not dropped. Sort rules by literal name; bit position is sorted
index 0..7. Exact possibilities only:
- missing_required/absent: declared required field
- null_disallowed/null: declared nonnullable field
- type_disallowed/boolean|integer|real|string: declared field with that kind
  NOT allowed; bool != integer, real != integer
- unknown_field/null|boolean|integer|real|string: absent declaration and
  contract unknown_fields=reject.
Structurally possible but unobserved rules remain valid zero counts; structurally
incompatible rules, duplicates, wildcards and arbitrary expressions refuse.
No declared rule automatically repairs or changes accepted data.

Independent per-row full issue set reconstruction (not capped A witnesses).
Reconcile complete per-field/reason/**kind** counts from actual A field
profiles and explicit contract, exact actual A accepted-valid/invalid counts,
full issue total and actual A first 64 issue witnesses. Distinct quarantine
records/reasons/witnesses and exact omitted counts verified against actual
L16. No quarantine line enters any diagnosis class. Accepted conformity is
null when no accepted rows (not 100% pass); original A source conformity
false with any quarantine or invalid accepted record.

Exact mutually exclusive table has 2^(rule count) * 2 rows, one for each mask
and has_other_violations boolean, even zero-count classes. Named mask identifies
*exactly which named* predicates occur on one accepted record; residual true
means one or more actual unselected issues exist on that same row. Mask=0
residual=false means truly conforming, mask=0 residual=true means invalid with
only unnamed issues. Each class counts accepted rows, exact named issue
occurrences (mask bit count × row count), exact residual issue occurrences
(not inferred by residual flag), and first physical ordinal/hash witness or
null if zero. Up to 512 occupied-class witnesses by construction.
All exact classes conserve accepted denominator and full issue totals;
rule margins independently match full issue triples. Separate inclusive table
for every nonempty named subset counts rows containing ALL its rules (other
named/unselected issues may also be present), split residual true/false.
Per-rule margin sole_named_rule_rows excludes other named matches, but may
have residual issues; sole_actual_issue_rows is bit-only residual=false;
overlapping_named_rule_rows and also_other_violation_rows are orthogonal and
may overlap each other. No group is labeled root cause; no exclusive
assignment, prioritization, or automatic choice across issues. Empty rule
subset intentionally excluded from inclusive table.

Outputs contain no row values, raw JSONL, full issue sets, or unselected
field labels. Explicit rule names/fields and original line digests may be
sensitive; digests are not privacy/authentication, synthetic test data only.
No risk score, probability, external source correctness or completeness.

Limits inherited A/L16 2MiB supplied raw JSONL, max 10,000 physical lines,
64KiB line/32KiB record, 1000 accepted rows, ≤32 declared fields/128 combined
observed+declared, 128 byte field names, 4096 byte string values, portable
exact integers, finite real, 1MiB canonical accepted row budget; actual A
validates all. New raw/canonical ≤4MiB inclusive, output ≤4MiB, rules ≤8,
512 class rows/witnesses, 255 inclusive support rows, 64 quarantine witnesses.
Invalid/digest/source/domain/caps/transport (UTF8/duplicate JSON key) refuse
sanitized stderr exit2, no partial stdout. Valid diagnostics exit0 even if
invalid rows present. Canonical sorting by literal Unicode key/name.

All four exact literal sources length+SHA preflight before A activation, A
compiled from held reviewed bytes; A's existing own literal loader separately
verifies and activates its three exact dependencies. API rechecks pins; no
unverified source/second activation, caller-directed module search, or
arbitrary code. Not a sandbox for malicious interpreter/std library or
concurrent filesystem modifications. Recommended isolated -I -B CLI.

From fresh extraction:
```sh
sha256sum -c portable_lattice/l13/contract-diagnosis/SHA256SUMS
python -B -m unittest -v portable_lattice.l13.contract-diagnosis.test_diagnosis
python -I -B portable_lattice/l13/contract-diagnosis/contract_diagnosis.py < portable_lattice/l13/contract-diagnosis/example.json | cmp - portable_lattice/l13/contract-diagnosis/example.expected.json
```
Actual fixture 5 physical lines: 2 overlapping named issues (one each),
1 residual-only invalid, 1 conform, 1 quarantine and 1 named-only invalid
physical accepted row (4 accepted, 1 rejected; 3 invalid, 1 conform). Exact
inclusive support A+B =1. Falsifier equal margins A=2/B=2 yet co-occurrence
2 versus 0 and valid rows 2 versus 0. 8 test methods; 65 independent full
direct accepted-row mask/subset oracle controls plus 65 rule-order repeat
checks; exhaustive all 512 occupied classes (512 accepted, 2304 issues,
8 marginal named counts 256, all-eight inclusive support 2), digest, unknown,
quarantine/empty/ordinal/physical line hash, scalar kind/Unicode, invalid
transport, actual A CLI and same-byte preactivation marker refusals.
No additional credit for repeated A or permutations. Source-only package
not merged, native, registry, installed, real data, external writes or deploy.
Claim #1 8254710351, #136 exact parent6358e00cec2ddc0c1e419d8ec0527ef77c6a3486,
observed main68e2d01c6b83d4d72a7ea6c371ce943fd99c47b9.
