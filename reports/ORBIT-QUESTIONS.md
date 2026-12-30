# Plain questions with checked local calculations

A small host can now propose a batch of calculations by sending just the questions. It does not need to name a route, invent JSON arguments or know an output path. The reader recognizes specific English forms. Unrecognized input, contradictory instructions and incomplete batches return a clarification request. The new interface adds **no calculation IDs**.

## Try it

Use one complete question. The standard input path keeps the question out of the process argument list. Review the literal values, selected field, units and assumptions on the first call. The second call uses the exact approved digest. No optional language model is required.

```sh
printf '%s\n' 'What is the median of [7, 5, 8, 19]?' |
  python3 -IBS scripts/cpu_assist.py --text
printf '%s\n' 'What is the median of [7, 5, 8, 19]?' |
  python3 -IBS scripts/cpu_assist.py --text --approve REVIEWED_DIGEST
```

The plan sorts the four rows, checks the returned row count, passes the central two values to a table summary, and checks that two were averaged. The answer is 7.5. Dates, non-decimal representations and very large integers are preserved as strings. The optional model cannot overwrite any selected answer.

To see supported examples run `python3 -IBS pocket.py pilot question`. To build an ordinary reviewable flow for several questions, give each its own argument.

```sh
umask 077
python3 -IBS pocket.py pilot question 'Sum of [7,5,8,19]' 'Mean of [7,5,8,19]' 'Median of [7,5,8,19]' --emit-flow > questions.json
python3 -IBS pocket.py pilot plan - < questions.json
python3 -IBS pocket.py pilot run - --approve REVIEWED_PLAN_SHA256 < questions.json
```

The first two values come from one shared calculation. The median uses two more steps. The results are 39, 9.75 and 7.5 in order. Exported flows include literal data. Store them like any other private input.

## Stdio MCP

Start the [local guide](ORBIT-GUIDE.md) and call `pocket_question`. Empty arguments return examples. An example batch follows.

```json
{
  "questions": [
    "Convert 2.54 cm to inches to three decimal places",
    "Calculate 52 choose 5",
    "What date is 5 working days after 2026-01-05?"
  ],
  "include_inputs": true,
  "budget": 8192
}
```

Expect `PLANNED` and `executed` equal to zero. The reviewed digest covers the question identities, literal values, data flow, projections, units and inventory version. Raw inputs are omitted from the default MCP preview. Setting `include_inputs` explicitly shows the parsed values. The review includes the actual checks and dependencies by stage. No approval flag is derived from the question.

Use `pocket_apply` with that `plan_sha256`, an unused request ID and `execute_authorized` set to true only after review. On `EXECUTED`, read `result.answers`. The three values here are `"1.000"`, `"2598960"` and `"2026-01-12"`. If the reply is abbreviated, call `pocket_result` with the request ID, result digest and a path from the review such as `["answers",1,"value"]`. Use `pocket_forget` to discard the saved plan and matching records. The ordinary expiry, interruption, resume and duplicate-request rules apply.

## Supported forms

| Use | Examples | Interpretation |
| --- | --- | --- |
| Exact counts | `15 choose 6`, `10 permute 3`, `18!` | Distinct objects without replacement, up to 500. |
| Radices | `Convert 7021 from base 8 to decimal` | Bases 2 through 36. Enter canonical digits without padding. |
| Measurements | `Express 12 feet in cm, rounded to 2 decimals`, `Round 999.5 to three significant figures` | Compatible units, rational conversion and half-even display. Absolute temperatures and changes are separate. Six decimal places by default. |
| Business calendars | `Working days from 2026-01-01 through 2026-01-09 except 2026-01-02` | ISO dates in 1970–2100, Saturday and Sunday excluded, no inferred public holidays. Ranges include both endpoints. Offsets start after or before the initial date. |
| Text | `Word count: A quiet room.`, `Reading time at 180 wpm: Some text`, `Count distinct code points: ééA`, `ARI readability: A short sentence.` | One optional space after the colon is a separator. The rest is literal. Code points and visible glyphs may differ. Reading time and readability are estimates. |
| Numeric lists | `Median of [9, 1, 4]`, `Mean of [1.2, 5.6]` | Also sum, minimum, maximum and count. Use JSON arrays with at most 256 finite entries. |
| Paired errors | `RMSE for actual [1,3] and predicted [2,1]` | Also MAE and bias. Pair by index. Errors are actual minus predicted. |
| Alternatives | `Minimax regret for payoffs [[3,0],[4,1],[1,6]]` | Integer utilities. Higher is better. Each row is an alternative, each column is a scenario. |
| Graphs | `Component count of graph with nodes ["A","B"] and edges []` | Cycle rank, components and edges of simple undirected graphs. A claimed connected graph triggers an additional check. |
| Case histories | `Peak open cases for intervals [[1,4],[3,5]]` | Integer seconds. Each interval is a separate case with its start included and end excluded. Total case seconds also supported. |
| Grouped CSV | `Sum of cost where team = A in CSV:` followed by a newline, header and rows | Exact case-sensitive header and group match. The reader checks the loaded row count and selected group key. No formula evaluation. |

A batch accepts up to eight questions of 4,096 characters each and 48,000 bytes in total. Supported punctuation is deliberately limited. Header and group names must be simple identifiers. Full domain checks still run in the workers. Any failed step withholds all answers in the batch. A verified prefix can be reused on the same request with explicit resume.

## Evidence

The [question-only receipt](receipts/t318-plain-questions.json) records 60 single-question approvals and 15 additional batches of eight. Every question was sent to a real local stdio server with **only its text**. The response digest, order, question binding and selected units were checked against the plan.

- 60 of 60 matched independent answers on the earlier CPU questions in 9.103 seconds including cleanup. Their wording was available while developing the reader.
- 120 of 120 matched the separate [synthetic fixture](../examples/orbit-plain.json) across 20 groups in 12.538 seconds including cleanup. The individual plans would require 132 steps. The batches executed 117 by sharing identical work.
- No provider calls or fees. CPU time and energy were not priced. Failure and completion rates are included in the receipt. These are controlled examples of supported forms. They do not establish general accuracy on free-form stories, unsupported languages or arbitrary user questions.

Reproduce with the commands below. The tests use synthetic data and approve only a fixed set of local operations.

```sh
python3 -IBS tests/test_questions.py
python3 -IBS tests/check_plain.py --print-fixtures | cmp - examples/orbit-plain.json
python3 -IBS tests/check_plain.py --run-reviewed-fixtures
```

The [negative tests](../tests/test_questions.py) also exercise corrupt syntax, mismatched numbers, external requests, duplicate IDs, changed text, unavailable runtimes, tiny responses and a graph that fails its declared connectivity check. No unsupported phrasing becomes permission to run a different operation.
