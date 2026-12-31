# How much did the study tools help?

Run from the repository root with Python 3.11 or newer.

```sh
python3 -I -B -S portable_study/compare_tasks.py
```

An absolute script path works from any directory. The script uses the standard
library, prints JSON containing every synthetic input, expected answer and
actual result, and exits unsuccessfully on a Pocket disagreement. It performs
no provider calls and incurs $0 in provider charges. Local compute and human
review time are excluded from the cost.

## What was compared

Both methods receive identical inputs. The reference answers were calculated
by hand before running the comparison. The simple methods intentionally model
specific spreadsheet and text-search shortcuts that a user can reproduce.
This is a targeted regression set. Its results cannot estimate model quality,
average user success, or the probability of success on unseen work.

| Requested output | Simple method | Pocket method | Cases |
|---|---|---|---:|
| Per-route millisecond changes or refusal for unmatched runs | Pair CSV rows by position after a length check | Assess by unique ID and reject incomplete joins | 6 |
| Unique quote, original page, character offset and raw span, or absence/ambiguity | First literal substring, respecting page scope | Whitespace-aware search with ambiguity detection | 7 |
| Inclusive start and finish for each task | Prerequisites and weekdays, with unlimited staff | Schedule accounting for owners and closures | 5 |
| Check a stated percentage against a quoted fraction | Locate the quote and leave arithmetic unchecked | Opt in to the rate check | 2 |

A **complete** result contains the requested set of IDs, a required refusal,
the required form of citation result (witness or status alone), or a definite
rate judgment. **Correct** requires an exact match to the full reference answer.
An incorrect or absent answer counts as a failure. Duplicate and renamed
routes require refusal even when the exports contain equal numbers of rows.

## Results on the fixed examples

| Method | Complete | Correct | Failed | Latency | Citations | Plans | Rates | Median for 20 tasks |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Simple methods | 13/20 | 8/20 | 12/20 | 2/6 | 4/7 | 2/5 | 0/2 | 0.098 ms |
| Pocket | 20/20 | 20/20 | 0/20 | 6/6 | 7/7 | 5/5 | 2/2 | 1.472 ms |

The four task columns report correct answers. Without the two new arithmetic
requests, the simple methods solved 8/18 and Pocket solved 18/18. The simple
methods left both rate checks unanswered. Five simple outputs looked complete
but had incorrect values. Timings shown are from a Python 3.12 run. A second
run under Python 3.13 returned the same answers. Timing varies by host.

## What the examples show

- The simple approach succeeds on an unchanged CSV order and a truncated
  export. With reordered rows it can return a full table with the wrong
  slow route. In the mixed case the true changes are −60, +6 and −1 ms.
  The first two routes improved and regressed respectively.
- Both methods locate an ordinary unique quote. The first-hit method also
  returns a witness when two pages contain the same line and misses the
  quotation split by a newline. A page constraint removes the ambiguity.
- Both methods respect a weekend. When Jo is listed twice with different
  capitalization and Monday is closed, the three jobs finish on January
  7, 8 and 9, 2025. Ignoring capacity and closures gives January 6, 3 and 7.
- A genuine quotation saying “30 of 50 finished” can accompany a false
  claim of 80%. Both text searches locate it. The separate arithmetic check
  flagged 80% and accepted 60%. This tests a single proportion, leaving
  interpretation, sampling quality, source reliability and broader factual
  support for independent review.

## Reproduction notes

Timing covers the in-memory batch, excluding interpreter startup, imports,
fixture construction, scoring, JSON export and file production. The scored pass
warms each method before 31 timed batches. Only the scored pass contributes
to task counts. Pocket performs additional validation and analysis. Its
extra work and wall-clock cost are included. The benchmark covers structured
answers. Document and workbook fidelity require the separate artifact checks.
## One no-tools session

A separate AI session with no project history and no tools received five tasks.
The prompts, recorded answer, independent reference values, and Pocket outputs are
in [session-results.json](session-results.json). Both scored 5/5 complete and
5/5 correct. This small comparison found no accuracy uplift over that model.
The Pocket replay took 0.596 ms for the median warm five-task batch here, with
zero provider calls. We did not measure the unaided session wall time or token
charges, so there is no model speed or price comparison. The trial asked for
structured answers only. The editable deliverables are evaluated separately
by test_deliver.py, test_word.py and test_workbook.py.

Run `python3 -I -B -S portable_study/compare_session.py` to rescore the captured
answer and replay the five Pocket tasks. Only one trial was scored. The other
31 batches estimate latency. The first task uses absolute tolerance 0.000005
for numeric fields. The exact sign-test task uses tolerance 0.0000000005.
All remaining fields must match exactly.
