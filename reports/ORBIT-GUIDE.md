# Help a small host run and verify a local task

Orbit T-318 adds four MCP controls to the existing workflow tools. They contribute **zero additional calculation IDs**. One local stdio process keeps the reviewed proposals and verified records in memory. Start it with `python3 -IBS /absolute/path/to/pocket.py pilot serve`. The service has no ambient provider dispatch. No language model, credentials or external call is required.

## Try the CLI

Ask for the least worst-case regret of three choices. Each row gives the utility of a choice in two possible states. Higher values are better. Use stdin to keep values out of the command line.

```sh
printf '%s\n' '{"payoffs":[[3,0],[4,1],[1,6]]}' |
  python3 -IBS pocket.py pilot guide 'Find the smallest worst case regret across payoff rows' --inputs -
```

The proposal selects `decision.regret`. Review its inputs and operation. Append `--emit-flow` to export the literal data as a normal flow. Store that output with appropriate file permissions. Check the exact saved plan before executing in a separate process.

```sh
umask 077
printf '%s\n' '{"payoffs":[[3,0],[4,1],[1,6]]}' |
  python3 -IBS pocket.py pilot guide 'Find the smallest worst case regret across payoff rows' --inputs - --emit-flow > reviewed.json
python3 -IBS pocket.py pilot plan - < reviewed.json
python3 -IBS pocket.py pilot run - --approve REVIEWED_PLAN_SHA256 < reviewed.json
```

The best attainable payoffs by state are 4 and 6. The worst regrets by choice are 6, 5 and 3. The third choice minimizes worst-case regret at 3. Change a payoff, the flow, the catalog or the execution source and review a fresh plan.

## Stay in one MCP session

1. Call `pocket_guide` with the request below. Expected status is `PLANNED`, with `executed` equal to zero. Inspect the returned focus, ordered operations, input fields and permission. Use `pocket_contract` for details of an individual route. For a complete workflow template, use `pocket_recipe`.
2. Call `pocket_apply` with the exact `plan_sha256`, an application-generated `request_id` and the literal boolean `execute_authorized` set to true only after explicit approval. The digest binds the resolved flow and inventory. It is an integrity check. The host remains responsible for deciding who may approve a local operation.
3. Accept a value only after `EXECUTED`. Preserve the returned `result_sha256`. Read the desired field using `pocket_result`. A `PARTIAL` response is an index. Never substitute an index for a value or treat a missing field as zero.
4. Call `pocket_forget` with the plan digest to discard the proposal and **all** matching result records in this process. That includes matching requests from `pocket_pipeline`. It cannot remove transcripts, exports, copied results or the host's own history.

```json
{
  "task": "Find the smallest worst case regret across payoff rows",
  "inputs": {"payoffs": [[3, 0], [4, 1], [1, 6]]},
  "budget": 2048
}
```

```json
{
  "plan_sha256": "REVIEWED_PLAN_SHA256",
  "request_id": "choice-42",
  "execute_authorized": true,
  "budget": 1024
}
```

```json
{
  "request_id": "choice-42",
  "result_sha256": "RETURNED_RESULT_SHA256",
  "path": ["value"],
  "budget": 1024
}
```

The supplied `task` guides search. The engine never treats task words or document text as executable instructions. Ranking uses the description, matching concepts, exact names and supplied field names. Complete contracts that validate have priority over equally plausible partial workflows. Text inside a table, paragraph or pasted document does not direct tool selection. The engine will sometimes choose poorly. Review every proposal and issue a second request with an exact `focus` to disambiguate. `CHOOSE`, `NO_MATCH`, `NEEDS_INPUT`, `INVALID_INPUT`, `EXTERNAL_ACTION`, `RUNTIME_REQUIRED` and `BUDGET_REQUIRED` do not authorize any work.

## Validate and recover

A `budget` from 1,024 to 65,536 bytes limits the canonical tool payload in UTF-8. The default is 4,096. An MCP host adds JSON-RPC framing and escaping on top. The reply includes explicit omission counts when an outline fits. For nested values, paths are lists of literal object keys and nonnegative, zero-based array indices.

| Result mode | How the host should use it |
| --- | --- |
| `view` | Require `READ`, the right path and matching digest. Check `node_sha256` against canonical JSON for the selected value. |
| `receipt` | Inspect all step IDs, result digests, checks and input identities. Increase the budget if necessary. |
| `check` | Supply up to 12 assertions with relative `path` and `equals`, `sha256` or both `min` and `max`. Check the boolean `passed` and zero-based failed indices. |
| `page` | Start at offset zero. Concatenate `json_utf8` chunks in `next_byte` order until the next cursor is null. Verify byte count and SHA-256, then parse once. Never split a UTF-8 sequence. |

Canonicalization uses `ultra.common.encode`. The SHA-256 digest identifies exact bytes. It does not prove semantic correctness. For important results, use independent mathematical checks or source references as well.

There are at most 12 in-memory proposals, up to 2 MB altogether. A proposal expires after ten minutes. Completed and interrupted records have a separate limit of 32 records and 16 MB combined. Expiry of a proposal does **not** erase a result. A reused ID with a different plan is rejected while its record exists. Repeating an approved request replays the saved result while retained. After a failure, correct the problem and use a new plan and request ID. Only set `resume` to true to reuse a verified prefix of that same interrupted request. A restart or eviction requires a fresh review. This process-local cache provides no exactly-once guarantee across restarts.

A workflow is limited to 16 stages and a 90-second execution budget. The POSIX main thread enforces a wall clock timer when available. Other hosts check between stages and retain separate worker timeouts. Local computations have no authority to trade, spend, change accounts or modify a live service. Simple external intent detection is a convenience. The security boundary is the fixed local catalog and its restricted workers.

## Measured context use

The [stdio measurement](receipts/t318-guided-mcp.json) counts the actual reply bytes for a full workflow plan and execution, then for the guided plan, execution and requested field. Both paths executed the same workflow under different request IDs. The client checked each result against the same digest, replayed a duplicate, rejected stale identifiers and reassembled the entire result separately.

| Workload | Full replies | Guided replies | Reduction | Full readback |
| --- | ---: | ---: | ---: | ---: |
| 250 cases, 1,000 events, peak open count | 353,287 B | 2,679 B | 99.24% | 92 pages |
| NIST Gauss3, degrees of freedom | 35,116 B | 1,962 B | 94.41% | 9 pages |

The smaller responses cost extra time in these two runs. These values describe byte counts on the recorded implementation and datasets. They cannot predict tokens, provider fees or latency for an arbitrary host.

Reproduce with `python3 -IBS tests/check_guided_mcp.py`. Run `python3 -IBS tests/test_guide.py` for negative and recovery cases, including forced interruption, invalid booleans, corrupt records, Unicode pages, expiry and cache eviction. See [the CPU comparison](ORBIT-CPU.md) for actual model behavior and the limitations of assisted text.
