# L10-B — exact unknown-eligibility arithmetic bounds

Original offline Python 3.10+ standard-library partial-identification
arithmetic on explicitly supplied synthetic survey records. Reuses pinned
reviewed L10 survey_flow.report; the source ZIP carries exact bytes and
integrated code imports the existing sibling.

```sh
python3 -B -m portable_lattice.l10.bounds.eligibility_bounds < portable_lattice/l10/bounds/example.json
python3 -B -m unittest discover -s portable_lattice/l10/bounds -v
```

One strict UTF-8 JSON envelope `{"records":[...]}`, at most 1 MiB and
5,000 records. Each record is L10's exact id, eligibility, invited and
response_status plus optional exclusion_reason. Unique nonblank IDs,
eligible/ineligible/unknown, invitation bool, none/partial/complete/
excluded states and L10's status/eligibility/reason constraints apply.
Duplicate JSON keys, malformed or numeric observations, extra fields,
duplicate IDs and limit violations refuse, fixed JSON stderr exit 2, no
partial stdout. API: bounds(records).

Four purely arithmetic fractions: complete or complete+partial recorded
response count over all eligible or invited eligible records. Known
eligible and known ineligible are fixed; all unknown eligibility records
may independently be assigned eligible or ineligible. Invitation and
recorded status stay fixed. Excluded and none are not numerator events.
Unknown records outside an invited denominator cannot enter that numerator.
No model or probability for which assignment is likely.

Proof of sharp endpoints conditional on positive denominator: write known
numerator N, denominator D; unknowns eligible if assigned are S possible
successes, F possible failures, Z outside-denominator records. With D>0,
minimum N/(D+F) assigns all failures and no successes; maximum
(N+S)/(D+S) assigns all successes and no failures. Adding an eligible
failure cannot increase the ratio, adding an eligible success cannot reduce
it. D=0 may make either preferred endpoint undefined: if the relevant
class is empty and the other nonempty, use that nonempty class instead.
If D=S=F=0 no valid positive-denominator assignment exists; both endpoints
are null, not zero. Every D=0 also has at least one undefined assignment
(all unknowns ineligible). No value is imputed for undefined assignments.
Each reported endpoint includes exact count witness for both eligibility
assignments across all three unknown categories (Z chosen ineligible for
the witness, irrelevant to that fraction) and the actual eligible numerator
and denominator before reduction. Fractions use exact reduced integers.
The known-only baseline is separately stated, null when D=0.

Fixture spans known eligible complete and uninvited, known ineligible
complete, unknown complete/partial/excluded/uninvited. Five tests include
250 seeded independent brute-force enumeration cases for four metrics
checking both endpoint witnesses and undefined/available states, 17 invalid
CLI requests and explicit zero-denominator cases. No raw respondent IDs
echoed; aggregate L10 report SHA-256 covers compact sorted ASCII JSON
without newline. Output sizing is bounded by aggregate counts only.

This is not a named standardized survey response rate, probability,
population estimate, causal effect, completeness or representativeness
claim. No provider, registry, network, external dependencies, dynamic
dispatch, input execution or writes.
