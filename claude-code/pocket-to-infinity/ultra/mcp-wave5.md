# MCP wave 5 (2026-12-30)

Dà standing approve-all; lanes must not idle. Registry single-writer
(backup `ultra/catalog-pre-mcp-wave5-backup.sqlite`, BEGIN IMMEDIATE,
0 dup in txn). Nothing executed from downloaded code; evilginx2 never.

## Headline

- Pocket **17,681 -> 18,223 records** (+542, idx 17682-18223), invocable
  **2,333 unchanged (honest)** — new items catalog-only pending download +
  activation vet; 26 study-only (copyleft). Disk ~62G free.
- Downloads: **42 quarantined** (1.856GB, 43 attempts, 1 timeout
  zhitongblog/solomd removed) from wave4 669 + remaining wave3 553 pool
  (1,222; stars order; 36 solo-large >300MB skipped/noted incl.
  LibreChat/dbx/TREK/FinanceToolkit/microsoft-mcp/supoclip/pipeshub;
  redhat-et/ripwire known actual-oversize skipped). Registry status
  updated to downloaded_quarantined for all 42. ouroboros, thesvg and
  OpenOSINT cloned successfully this wave after wave4 timeouts.
  Remaining pool after batch: 1,180.
- Activation vet: **PASS 0** — static vet 42 repos, smokes STOPPED on
  execution-risk fresh-approval demand (wave4 question still open).
  STATIC_ONLY 16, STUDY_ONLY 9, BLOCKED_KEY 14, FAIL 3.
  Approval question in `ultra/mcp-wave5-vet.json`.

## Stars 15-29 enrichment

40 paced search calls, bands 15..19 and 20..24 split to singletons
(totals 1,607 / 1,108 > 1,000), 25..29 paged (874), no 429/403.
3,588 enriched, 911 in held manifest: **542 candidates**
(MIT 408, Apache 99, 26 copyleft study-only), 49 already registered,
244 stale, 64 no license, 8 farm, 2 dup, 2 x402. All 542 registered
catalog-only. Detail `ultra/mcp-wave5-enrichment.json` (candidates in
parts on GitHub; enriched cache `mcp-wave5-enriched.json` local).

## Next queue

1. Dà answer smoke approval question (wave4+5 STATIC_ONLY) -> smokes
   -> flip PASS-only.
2. Download next batch: remaining pool 1,180 (wave5 542 catalog-only
   join queue behind older pool, stars order); solo large clones;
   solomd solo retry.
3. Enrich stars 10-14 band / category queries; ~105k manifest still
   held, mostly 0-star single-source — do not bulk-register unenriched.
4. Composio key (2,444 unlock), free keys (+87), T-001 Releases move
   before 2027-01-01 link expiry. Owner decisions unchanged from wave4.
