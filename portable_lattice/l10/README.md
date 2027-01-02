# Lattice L10 — survey flow denominator accounting

Reconcile one explicitly classified record per respondent into exact
eligibility, invitation, response and exclusion counts. Distinguish all
known eligible respondents from invited known eligible respondents when
calculating descriptive fractions. Keep unknown eligibility and ineligible
records visible instead of hiding them in the denominator. Committed
examples are synthetic and make no survey representativeness, population
response-rate, causal or quality inference.

Requires Python 3.10+ (verified on 3.12.16), no dependencies, network,
installations, account access, external survey calls or writes to inputs.

```sh
python3 -I -B survey_flow.py < example.json
python3 -B -m unittest -v test_survey_flow
sha256sum -c SHA256SUMS
```

Direct API: `report(records)`. CLI reads one strict UTF-8 JSON object
containing exactly `records`, an array of objects. Success produces
deterministic JSON, exit 0; invalid input exits 2 with static stderr and
no partial stdout.

## Record state contract

- `id`: unique, nonblank, literal string up to 128 UTF-8 bytes. No
  case folding, Unicode normalization, trimming or coercion to identify a
  respondent. IDs should be pseudonymous on real authorized inputs;
  duplicate exact IDs refuse instead of silently dropping rows.
- `eligibility`: **eligible**, **ineligible**, or **unknown**. These are
  supplied classifications, not inferred.
- `invited`: exact JSON boolean.
- `response_status`: **none**, **partial**, **complete**, or **excluded**.
  A record not invited must have status none. Invited records can have
  any of the four states. Invitation may precede the final eligibility
  determination, so invited ineligible/unknown responses are valid recorded
  observations, reported in their own stratum and never included in known
  eligible fractions. No event chronology or retrospective transition is
  inferred from the final state.
- `exclusion_reason`: required for excluded, a literal reason code
  starting with lower-case letter then up to 63 lower-case ASCII
  letters/digits/underscores (e.g. quality_control or withdrawn). For
  all other statuses reason must be absent or null. Codes are caller
  assertions, not validated findings. Excluded means a recorded
  post-invitation outcome withheld from the partial/complete numerator;
  the prior response stage is not inferred. No records are deleted.

## Exact output

Top-level total_records, total_invited, total_not_invited,
eligibility_counts and response_status_counts explain every observed row.
For each eligibility stratum, by_eligibility records the exact number of
records, invitations, non-invitations, all response status counts, invited
response status counts and exclusion reason counts. Reasons also aggregate
across strata. Thus total_records = total_invited + total_not_invited =
sum eligibility counts = sum response status counts. Every stratum
conserves records similarly; excluded reason counts sum to excluded count.

All fractions are `{"numerator":N,"denominator":D,"ratio":R}`: ratio is
the exact reduced rational string (integer for denominator 1 after
reduction); null when D=0. Raw numerator and denominator remain present
even when the reduced ratio is equal across different denominators.
For known eligible records only:

| Fraction | Numerator | Denominator |
|---|---|---|
| eligible_invited | invited | all eligible |
| eligible_complete | complete | all eligible |
| invited_eligible_complete | complete | invited eligible |
| eligible_nonexcluded_recorded_response | partial + complete | all eligible |
| invited_eligible_nonexcluded_recorded_response | partial + complete | invited eligible |
| invited_eligible_excluded | excluded | invited eligible |

All eligible/invited eligible denominators retain eligible excluded, none,
and (for all eligible) not invited records. Excluded outcomes remain
reported but never in partial/complete numerators. Unknown and ineligible
records are neither eligible numerator nor eligible denominator. These are
descriptive supplied-record fractions, not a standardized survey response
rate (e.g., no adjustment or estimation for unknown eligibility),
probability-weighted estimate, study inference, imputation, or claim
of sample representativeness. `observation_only: true` marks the scope.

## Limits, privacy and provenance

Strict CLI cap 1MiB; direct API max 5,000 records, field schema fixed,
IDs up to 128 UTF-8 bytes and reason codes up to 64 ASCII characters.
Duplicate JSON object keys, invalid Unicode, contradictory records,
unknown enums, extra keys, non-boolean invitations, malformed transport
and unexpected numeric JSON values refuse. IDs are not emitted; grouped
reason codes can still be sensitive. Never publicly share confidential
counts or reason categories; use only authorized inputs.

Original project-specific implementation; no copied third-party
implementation, dependency, or independent license grant. Owner's
release/licensing decisions apply. Base `69ca61a43e267439fd10e0c803a3908a2ca6eb5f`,
claim #1 comment 8243656270. Distinct from L06's missingness/co-occurrence
and generic denominator fixtures: this tool reconciles explicit
eligibility-and-invitation response flow. No live registry, provider
or deployment change. Next: integration lead independently review and
replay exact source before considering a route. See VERIFICATION.json
and test transcript.
