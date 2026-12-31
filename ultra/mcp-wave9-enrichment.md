# MCP wave 9 enrichment — stars:1 remainder (2026-12-31, metadata only)

Dà approved wave 8 + keep going 2026-12-31 04:01 CT. Metadata only:
no code downloaded, registry read-only and not written (19,129 records
at read and at end), nothing pushed to GitHub (wave8 lane owns pushes;
these files commit in a following wave). Candidates NOT registered —
single-writer registration lane owns that, dedupe again in its txn.

## Result

- **1,740 candidates** (1,689 permissive, **51 study-only** copyleft),
  stars {'1': 1,737, '2': 3}; licenses MIT 1,387, Apache-2.0 285,
  AGPL-3.0 30, GPL-3.0 15, CC-BY-4.0 9, ISC 3, GPL-2.0 3, MPL-2.0 2,
  CC0-1.0 2, MIT-0 2, EPL-2.0 1, UPL-1.0 1.
- Search calls: 190 counted against cap (+1 made but unsaved in the
  quota crash below = **191 actual**), paced 2.5s, reppiks490 explicit,
  no 429/rate-limit hit. Hard stop = call cap at
  `s1:2026-05-16..2026-05-31 p2` (resumable cache).
- Enriched 15,745 unique (all new vs wave8 enriched), in held manifest
  2,183 (13.9%), not in manifest 13,562. Filtered from in-manifest:
  already registered 100, no known license 278, x402 54, owner-farm 8,
  basename dup 3. Zero overlap with wave8 candidates (also deduped vs
  wave5–7 candidate lists).
- Filters identical to wave8 lane B: `mcp server stars:N
  pushed:>=2025-12-30 archived:false fork:false` + created sub-band;
  known SPDX, farm/x402/no-license excluded, copyleft study-only.

## Bands completed / truncations

- `s2:pre2024` done: total 22 (3 candidates, the stars:2 above).
- `s1` 2026 created Jun–Dec complete, no leaf truncation: month totals
  Dec 3,081, Nov 2,697, Oct 2,532, Sep 1,817, Aug 1,746, Jul 1,899,
  Jun 1,795 — far larger than s2 months, hence cap consumed here.
  Sub-banded month → half-month → week when total >1,000.
- `s1:2026-05` partial: total 1,837; May 16–31 total 983, page 1 only.
- Truncated 2026 halves from wave8 **not reached** (cap): s4 H2 1,141 /
  H1 1,311, s3 H2 2,056 / H1 1,962, s2 H2 4,160 / H1 3,562 — still
  truncated at first 1,000 each in wave8 enriched.

## Incidents (recovered)

- Disk-quota crash at call 158 saving the cache (49GiB free on fs;
  transient quota, write test passed after). Cache intact at 157 calls /
  13,082 unique; 1 call's page lost and refetched on resume. Saves now
  compact + atomic tmp/rename.
- `s1:2026-08-16..31` returned 99 items on page 1 (total 957) and was
  wrongly marked complete; paging now continues until total reached,
  band re-queued and refetched complete on resume. Band audit after:
  no short/truncated leaf bands.

## Files

- `ultra/mcp-wave9-enrichment.json` (full, with candidates),
  `ultra/mcp-wave9-enrichment-meta.json` (no candidates),
  `ultra/mcp-wave9-candidates-part0..8.json` (200×8 + 140 = 1,740,
  verified unique and matching enrichment),
  `ultra/mcp-wave9-enriched.json` (resumable cache),
  `ultra/mcp_wave9_laneB.py`, `ultra/mcp-wave9-laneB.log`.

## Next queue (estimates from observed totals)

1. Finish s1: May rest ~18 calls, Apr–Jan 2026 ~80, 2025 ~26,
   2024/pre2024 ~2–4 → ~128 calls. Resume script as-is (raise cap);
   queue order already continues May → older → truncated bands.
2. Truncated 2026 halves: s4 quarters ~28 calls, s3 two-month ~42,
   s2 months ~84 → ~154 calls, dedupe vs wave8 enriched already in
   script (candidates counted new-only).
3. Register wave8 (1,046) + wave9 (1,740) candidates single-writer
   before more enrichment if queue size matters: 2,786 unregistered
   candidates already, 95 study-only across both waves.
