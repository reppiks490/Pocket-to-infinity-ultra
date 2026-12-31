# E05 (L11-A) — longitudinal survey evidence workflow

Original fixed, synthetic-input, offline standard-library Python 3.10+
workflow. Imports the exact reviewed L10 survey_flow.report, L12
attrition.audit and L11 group_split.split modules, without changing them.
Use from portable source ZIP root:

```sh
python3 -m portable_lattice.l11.e05.workflow < portable_lattice/l11/e05/example.json
python3 -B -m unittest discover -s portable_lattice/l11/e05 -v
```

One UTF-8 JSON envelope (<=2 MiB), exactly:
- waves: explicit ordered unique identifiers, 1–64.
- roster: 0–1,000 distinct {record_id,group_id}; nonblank text, 128 UTF-8
  bytes per ID. Same group may contain multiple members.
- observations: existing roster IDs and waves only, unique (id,wave),
  fields {id,wave,eligibility,invited,response_status,exclusion_reason?}.
  L10 eligibility/status/reason rules apply. Total roster x waves <=16,000.
- partitions: explicit L11 weighted labels and positive integer weights.
- salt: L11 nonsecret bounded string, explicitly synthetic/public;
  never a secret, credential, or privacy guarantee.

Each wave's L10 input is just the supplied records for that wave sorted
by ID, with wave removed. Unknown and ineligible screening responses are
retained as evidence, never eligible numerators. L12 receives only known
eligible or known ineligible rows. Eligible partial/complete counts
observed, eligible none counts missing, eligible excluded also counts
missing but is identified distinctly in projection. Known ineligible data
never becomes eligible observed. No synthetic row for missing enrollment,
unknown eligibility, or unreported observation. Roster members without any
known record are outside L12's reported-ID union and explicitly identified.
Projection lists all six states per wave, distinguishes unknown eligibility
from no row, includes per-partition state counts and counts of distinct groups
with known records. L12's internal unknown combines unreported/unknown
eligibility for IDs with known reports elsewhere.

L11 assigns each group once from the roster and caller's salt/weights; all
members share that assignment across waves. Partition weights are not exact
record quotas, balance, privacy, random sampling, or generalizability. No
training, permanent dropout or representativeness inferred.

Every stage identifies canonical input/result SHA-256 (sorted keys, compact
ASCII JSON, escaped Unicode, no trailing newline). CLI request SHA identifies
exact input bytes, including formatting. Projection independently hashes the
exact list handed to L12. Conservation verifies roster/wave, input/projected
counts, L10/L12 eligibility and numerator correspondence, partition-state
counts, attrition universe and partition-group accounting. Invalid
request/reference/status/duplicate keys or rows/limits fail closed, fixed
stderr JSON, exit 2, no partial stdout. Output bound 12 MiB + LF. Output may
contain supplied record/group IDs, so preserve user handling restrictions.
No network, data providers, registry, dispatch, source updates, or code
execution from input.

Fixture shows a known eligible return after exclusion, later entrants, two
reported unknown eligibility records, unreported cells, roster IDs without
known records, and shared groups. Test suite checks 24 invalid CLI requests,
stage input and output hashes, exact semantics, order independence and empty
projection. Dependencies in source ZIP are exact bytes from verified L20
ZIP, recorded in MANIFEST.json; integrated source imports established siblings.
