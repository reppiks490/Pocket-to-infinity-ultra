# MCP wave 6 (2026-12-30)

Dà standing approve-all; lanes must not idle. Registry single-writer
(backup `ultra/catalog-pre-mcp-wave6-backup.sqlite`, BEGIN IMMEDIATE,
0 dup in txn, dedupe assert). Nothing executed from downloaded code;
MCP smokes NOT run — await Dà approval (wave4/5 question still open).

## Headline

- Pocket **18,223 -> 18,629 records** (+406, idx 18224-18629), invocable
  **2,333 unchanged (honest)** — new items catalog-only pending download +
  activation vet; 18 study-only (copyleft). Disk ~56GiB free.
- Downloads flipped to downloaded_quarantined: **62 unique, 7.579GB**
  (lane A 43 / 1.211GB + lane C solo-large 19 / 6.368GB, 0 overlap;
  9 study-only incl. NOASSERTION supoclip/pipeshub/BetterSPICE).
  Registry paths/bytes/study-only flags written for all 62.

## Lane A — download batch

45 attempts from pool 1,722 (1,180 older remaining + 542 wave5 catalog;
1,680 eligible, 41 solo-large >300MB skipped, redhat-et/ripwire known
oversize skipped): **43 cloned quarantined, 1.211GB**, 2 failures
(zhitongblog/solomd clone timeout — later landed via lane C solo;
jackson-cmd/zeus-options-terminal PolyForm timeout, catalog-only).
Remaining pool after batch: 1,679 (wave6 406 join behind, stars order).
Detail `ultra/mcp-wave6-downloads.json`.

## Lane B — stars 10-14 enrichment

34 paced search calls, band 10..14 split to singletons 14/13/12/11/10
(totals 447/515/556/649/810), no 429/403 hard stop. 2,977 enriched,
661 in held manifest: **406 candidates** (MIT 316, Apache-2.0 67,
ISC 3, MIT-0 1, CC0 1; 18 copyleft study-only: AGPL 14, GPL 3, MPL 1),
35 already registered, 160 stale, 48 no known license, 7 x402,
3 farm, 2 basename dup. All 406 registered catalog-only.
Detail `ultra/mcp-wave6-enrichment.json` (candidates; enriched cache
`mcp-wave6-enriched.json` local + delta archive).

## Lane C — solo-large

38 assessed (wave5 skipped_large), **19 downloaded quarantined,
6.368GB** (LibreChat, dbx, TREK, FinanceToolkit, supoclip, pipeshub,
microsoft/mcp, Tools3000, OpenTodo, solomd, terravision,
genmedia-creative-studio, BetterSPICE, purple, soundbox, ethora,
levelrail, deoptfuscator, omni-macos), **19 deferred**: ripwire
(known actual oversize) + 18 batch-cap (filex, aiworkdeck,
design-os-studio, ontology-atlas, Aria-Icons, SwarmLLM, msp-skills,
universal-netlist, shuttle, adOmnia, dbine, appwrite/mcp,
mikrotik-mcp, DevProjex, proxy-workbench, Fission, agent-bom, yuva).
Detail `ultra/mcp-wave6-solo.json`.

## Next queue

1. Dà answer smoke approval question (wave4+5 STATIC_ONLY, now wave6
   downloads too) -> sandboxed smokes -> flip PASS-only.
2. Download next batch: remaining pool 1,679 + wave6 406 catalog-only
   (stars order); solo-large deferred 18 (cap-sized batches) + ripwire
   oversize decision; zeus-options-terminal solo retry (study-only).
3. Enrich stars 5-9 band / category queries; ~105k manifest still held,
   mostly 0-star single-source — do not bulk-register unenriched.
4. Composio key (2,444 unlock), free keys (+87), T-001 Releases move
   before 2027-01-01/02 link expiry. Owner decisions unchanged.
