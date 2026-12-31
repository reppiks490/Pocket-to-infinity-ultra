# Pocket to Infinity Ultra · Matched study

Two benchmark runs can improve on average and still hide a much slower query.
Give Pocket the measurements and an optional rule for what counts as a regression.
It joins by ID, checks the rule, and produces a review packet you can edit.

## First run

Use Python 3.11 or newer. From the repository or extracted handoff root run

```sh
python3 -I -B pocket.py study doctor
python3 -I -B pocket.py study demo --lite --out quick.zip
python3 -I -B pocket.py study verify < quick.zip
```

Open **report.html** in the ZIP after extraction. The example is synthetic.
Average latency falls by 20.42 ms, but the fuzzy query rises from 214 to
226 ms, over the 5 ms limit. Check **Show only regressions** to isolate it.
The implementation plan uses six tasks over eight workdays, ending May 13.
The report works on phones and desktops without JavaScript or network access.

With the two Office libraries in [requirements.txt](requirements.txt) already
available in the selected Python installation or virtual environment, omit
`--lite` for native Word and Excel files. The CLI never installs packages.
Run the standalone entry instead of the top-level command when copying only
this folder, for example `python3 -I -B study.py demo --out report.zip` inside it.

## Use your own measurements

Edit [example.json](example.json). Keep each identifier stable across runs.
For a minimal example, save this object as study-input.json.

```json
{
  "title": "Render time review", "question": "Did rendering get faster?",
  "metric": "Render time", "unit": "ms",
  "rows": [
    {"id":"intro","before":21,"after":18},
    {"id":"timeline","before":38,"after":32},
    {"id":"titles","before":27,"after":30}
  ],
  "objective": {"better":"lower","min_gain":2,"max_regression":1}
}
```

```sh
python3 -I -B pocket.py study analyze < study-input.json
python3 -I -B pocket.py study build --out review.zip < study-input.json
python3 -I -B pocket.py study check < study-input.json
```

The last command is for continuous integration. It prints the analysis and
returns 2 when review is needed, including for this example. It returns 0
only for a target met without flagged evidence or caveats. A failed input
returns 3 and an unavailable Office runtime returns 4. Use `analyze` to get
a result regardless of verdict. Existing ZIP paths are never overwritten.

## Contracts

- `study list` prints the four tool contracts. Use exactly one of `rows`
  and `runs`. The latter contains `before` and `after` **CSV strings** with
  header `id,value`. Duplicate and unmatched IDs are rejected. Order is unrestricted.
  Use 2–500 pairs with finite numbers from −1e9 to 1e9. Use ordinary decimal
  measurements within Excel's 15 significant digits. For high precision, keep
  the original data. Spreadsheet recalculation may differ at precision limits.
- The mean and median describe after minus before. A gain points in the
  preferred direction. Any individual loss strictly above the limit takes
  precedence. Otherwise compare the paired 95% Student t interval for the
  mean gain with the minimum. The entire interval must meet the threshold to
  pass. A straddling interval is inconclusive. Constant differences, fewer
  than ten pairs and absent citations trigger review. The interval assumes
  independent pairs and normal differences. The exact two-sided sign test
  omits ties and returns one for all ties. It tests directional balance.
- Optional `sources` hold titled pages of supplied text. `claims` reference
  one source ID and optionally a page number. Quotes are case sensitive and
  whitespace is collapsed for matching. Ambiguous hits include overlaps.
  Start offsets count Unicode code points from zero. End offsets are exclusive.
  Optional `check_rate: true` compares one unsigned percentage against a
  single count ratio, such as “30 of 50”, “30 out of 50” or “30/50”.
  It rounds half up to the stated digits. It checks arithmetic only.
  Verify context, source authenticity and interpretations independently.
- An optional `plan` supplies Monday–Friday work, explicit holidays and
  dependencies. Each owner has one slot. Among tasks eligible to start earliest,
  prioritize the longest remaining chain and then ID. Waiting days measure
  owner contention. This heuristic does not guarantee a shortest schedule.
  Up to 40 tasks with 1–30 days each. Study dates must fit 1970–2100.
- Input is literal UTF-8 JSON up to 1 MiB. Supply excerpts for large sources
  within 25 sources, 40 pages per source, 16,000 characters per page and
  160,000 combined characters. There are at most 40 citation checks. Split
  independent studies across requests. Preserve complete pairs within a study.
  This kit has no caller-directed executable or network calls.

## Contents and reuse

The bundle includes report.html, review.md for a pull request, study.json and
manifest.json. Plans add timeline.svg and dependencies.drawio with editable
shapes and connectors. The full version adds report.docx and study.xlsx.
Change the blue cells in Excel to explore alternatives. Formulas and two
native charts use the paired measurements. Source checks and dates are
snapshots. Regenerate all reports from the changed inputs before sharing.
Only cited excerpts, claims and identifiers are included in the output, along
with supplied measurements, labels and task details. The source pages stay
out of the report. Keep original input for replay. ZIP verification checks
internal consistency against unsigned hashes. It cannot authenticate a sender.

## Connect a fresh AI session

A host with local MCP stdio support can launch the following process from
any directory. Use its own reviewed interpreter with both Office packages
available if you want the full bundle.

```sh
python3 -I -B /absolute/path/to/pocket.py study mcp
```

Use `study_assess` with the study object directly, `study_evidence` with
sources and claims, or `study_plan` with the plan object directly.
`study_bundle` takes `{"spec": <study object>, "office": true}`. It defaults to
the standard-library version. The second MCP content item is an embedded
ZIP resource with a base64 blob and a separate SHA-256 in structuredContent.
If your host cannot save embedded resources, use the CLI. This is a separate
local server. Existing Pocket MCP names, permissions and registry counts are
unchanged. A GitHub link alone does not grant execution to an AI host.

See [MEASUREMENTS.md](MEASUREMENTS.md) for comparative results and
[PROVENANCE.md](PROVENANCE.md) for scope, dependencies and verification.
