# MCP wave 9 registration — 2026-12-31 daily lane

Catalog-only registration of the staged wave-9 stars:1 candidates.
Nothing downloaded, nothing executed, no GitHub push fired this run
(push-all batches 2-8 and fresh-delta upload remain approval-blocked;
owner asked to stop approval-card floods 2026-12-31).

- Records: 20,175 -> **21,915** (idx 20176-21915), added 1,740, dup 0
  (name+URL dedupe asserted in txn), single-writer, backup
  `ultra/catalog-pre-mcp-wave9-backup.sqlite`.
- Study-only (copyleft): 51. Licenses: MIT 1,387, Apache-2.0 285,
  AGPL-3.0 30, GPL-3.0 15, CC-BY-4.0 9, ISC 3, GPL-2.0 3, MPL-2.0 2,
  CC0-1.0 2, MIT-0 2, EPL-2.0 1, UPL-1.0 1.
- Invocable headline unchanged: **2,358** (1,000 bound + 921 native/
  connected + 370 + 60 public-API + 7 activated-venv). Records !=
  invocable != unique capabilities (unique est. 2,084 at 2,333).
- Registry split after: blocked-on-connect 4,827; catalog-only
  downloadable 5,817; metadata-only-no-source 4,005; downloaded
  quarantined 1,918; vetted-data-only suspicious 1,308 / clean 803;
  ChatGPT-directory-only 416; vetted-metadata-only 142; no-real-
  implementation 105; unknown 53; injection-flagged-do-not-load 6.
- Disk: 52G free / 150G. Usage: 10% of free weekly limit used
  (resets Jan 6 17:31 CST) — no stopping-point packaging trigger.
- Verified: `pocket.py counts` total 21,915, mcp 7,340;
  `pocket.py invoke 20176` shows catalog-only blocker, not runnable.
- Script: `ultra/register_mcp_wave9.py`; result:
  `ultra/mcp-wave9-register-result.json`.

## Next queue
1. Owner tap / always-allow: push-all batches 2-8
   (`ultra/tools/pushall.py 2`), then fresh-delta remaining 257 files
   (9 batches), ACCESS merge + Issue #5, delete linked chunks.
   Include this wave-9 registration (script, result, this report,
   registry state) in the next push batch.
2. T-001 Releases / durable private storage before Jan 1-2 link
   expiry (repo public by owner decision; Releases not private).
3. Wave-9 enrichment remainder (~128 calls s1 older bands, ~154
   truncated s2-s4 halves) and quarantined-download/activation
   smokes for registered waves 8-9, benefit-ranked, quarantine
   protocol, fresh execution-risk approval = stop and relay.
4. Composio key (2,444 blocked) and free keys (Firecrawl/Tavily/
   Exa/Groq/OpenRouter/BLS) — owner-supplied, never spend.
