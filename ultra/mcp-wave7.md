# MCP wave 7 (2026-12-31)

Dà standing approve-all; lanes must not idle. Registry single-writer
(backup `ultra/catalog-pre-mcp-wave7-backup.sqlite`, BEGIN IMMEDIATE,
0 dup in txn, dedupe assert). Nothing executed from downloaded code;
copyleft/source-available/NOASSERTION study-only. Smoke lane flipping
in parallel preserved (invocable 2,333 -> 2,345 by that lane, +12;
this wave flipped none invocable).

## Headline

- Pocket **18,629 -> 19,129 records** (+500, idx 18630-19129),
  invocable **2,345** (smoke-lane flips; wave7 new items catalog-only
  pending download + activation vet; 19 study-only).
- Downloads flipped to downloaded_quarantined: **68 unique, 7.428GB**
  (lane A 44 / 2.127GB + lane C solo 24 / 5.302GB, 0 overlap;
  13 study-only). Registry paths/bytes/study-only flags written.
  Disk ~52G free at register (guardrail review 40G).

## Lane A — download batch

45 attempts from pool 2,066 (1,679 wave6 remaining − 19 wave6 solo
landed + 406 wave6 catalog-only; 2,040 eligible, 25 solo-large
>300MB skipped to lane C, ripwire known-oversize to lane C):
**44 cloned quarantined, 2.127GB**, 1 failure
(genomoncology/biomcp actual oversize 433,305,534B removed, solo
queue). jackson-cmd/zeus-options-terminal solo retry landed
289,396,428B study-only (PolyForm). 6 study-only successes.
Remaining queue after A+C: 1,998 (wave7 500 catalog join behind,
stars order). Detail `ultra/mcp-wave7-downloads.json`.

## Lane B — stars 5-9 enrichment

47 paced search calls, band 5..9 split to singletons
(totals 9:935 complete / 8:1,173 / 7:1,441 / 6:1,794 / 5:2,514;
GitHub search 1,000-result cap truncates 8/7/6/5, stars:6 paging
drift stopped at p6/599 fetched), no 429/403 hard stop.
4,534 enriched, 898 in held manifest: **500 candidates**
(MIT 390, Apache-2.0 84, ISC 3, BSD-3 2, Unlicense 1, AFL-3.0 1;
19 copyleft study-only: AGPL 9, MPL 6, GPL 4; per-star
9:118 8:123 7:103 6:51 5:105), 29 already registered, 278 stale,
75 no known license, 10 farm, 6 x402. All 500 registered
catalog-only. Detail `ultra/mcp-wave7-enrichment.json` (candidates;
enriched cache `mcp-wave7-enriched.json` local + delta archive).

## Lane C — solo-large

26 assessed (wave6 deferred 18 + ripwire + 7 newer skipped-large
wave5/wave6 catalog), fresh API metadata 4 paced search calls,
9GB batch cap (actual+predicted), disk floor 40GiB:
**24 downloaded quarantined, 5.302GB** incl. redhat-et/ripwire
528,804,268B (wave4 actual-oversize resolved, Apache-2.0),
filex, aiworkdeck, design-os-studio, ontology-atlas, SwarmLLM,
universal-netlist, shuttle, adOmnia, dbine, appwrite/mcp,
mikrotik-mcp, DevProjex, proxy-workbench, Fission, agent-bom,
yuva, x0x, research-methods-mcp, www.gamedev.pl, assay,
cosmo-datamind, pandaward, RE-call. **2 deferred clone-timeout**
(900s, partials removed): LeulAria/Aria-Icons,
Servosity/msp-skills. Runtime restart interrupted first run during
Aria-Icons; 5 verified checkpoints resumed, counted toward cap.
Detail `ultra/mcp-wave7-solo.json`.

## Next queue

1. Download next batch: remaining queue 1,998 + wave7 500
   catalog-only (stars order); solo retry Aria-Icons + msp-skills
   (longer timeout / partial-clone) + biomcp solo.
2. Enrich stars 1-4 band / category queries (search-cap truncation
   grows; consider created/pushed sub-bands); ~105k manifest still
   held, mostly 0-star single-source — do not bulk-register
   unenriched.
3. Activation vet / smokes for wave7 downloads (68) under Dà
   approve-all smoke lane; flip PASS-only.
4. Composio key (2,444 unlock), free keys (+87), T-001 Releases
   move before 2027-01-01/02 link expiry. Owner decisions unchanged.
