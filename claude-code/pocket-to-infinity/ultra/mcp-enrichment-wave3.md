# MCP stars/maintained enrichment wave 3 (2026-12-30)

Dà standing approve-all. Script `ultra/mcp_enrichment_wave3.py`, manifest
`ultra/mcp-enrichment-wave3-manifest.json`, enrichment cache
`ultra/mcp-enrichment-wave3-enriched.json`. Metadata only during enrichment
(no clone of unvetted); downloads shallow quarantined (`--depth 1 --no-tags
--single-branch`, LFS smudge skipped, hooks path nulled) in
`references/downloads/`. Nothing executed/installed/imported.

## Headline

- Pocket **16,401 -> 17,012 records** (+611, idx **16402-17012**; 578 kind=mcp,
  33 kind=frontier). Invocable **2,333 -> 2,333 (unchanged, honest)** — none
  keyless-verified; 28 `downloaded_quarantined_pending_vet_activation`,
  583 `known_oss_package_or_mcp_server_downloadable`, blocker on every record:
  activation vet pending, stars/pushed/license recorded, provider API
  key/OAuth may be required if it wraps a third-party service. Copyleft
  (AGPL/GPL/LGPL/MPL/CC-BY-SA, 64 records) marked STUDY-ONLY in blocker.
- Downloaded top batch **28/30, 1.651 GB** quarantined (10 already present
  from an interrupted first pass when the egress proxy died mid-wave;
  registry was untouched at that point, rerun resumed cleanly).
  2 clone timeouts at 180s removed and registered catalog-only with note:
  `Q00/ouroboros`, `glincker/thesvg`.
- Disk **64G free** of 150G after (40G guardrail not approached).
- Registry single-writer: backup
  `ultra/catalog-pre-mcp-enrichment-wave3-backup.sqlite`, `BEGIN IMMEDIATE`,
  dedupe inside transaction (0 dup in txn), idx from in-txn max. Verified
  post-commit + `pocket.py search Windows-MCP` hits idx 16410
  downloaded_quarantined.

## Enrichment (GitHub API metadata only)

- **2,829 unique repos enriched**: 38 authenticated connector
  `search_repositories` calls (star-banded `mcp server` queries covering all
  2,203 repos with stars>=100, since search exposes only first 1,000 results,
  plus 14 category queries at stars>=30: finance/trading/stock/search/
  database/browser/memory/security/data/pdf/excel/crypto/news/quant),
  paced 2.5s; plus 38 unauthenticated direct `GET /repos/{owner}/{repo}`
  for top-scored bulk-only corr=2 candidates (2 more HTTP 404 = repo
  gone/private). No 429/403 rate-limit hit; direct lane stayed within the
  60/hr unauthenticated quota with buffer.
- Intersected with held manifest: **1,086 in manifest**, 1,743 enriched repos
  not in manifest (not registered — this wave registers only from the held
  manifest), 199 already registered.
- Direct bulk-pool sample confirms the wave-2 spam verdict: of 38 top-scored
  bulk-only candidates, 24 had **0 stars**, only 2 passed thresholds
  (`nanafy/memhole` 198 stars, `bijectivelabs/trading-research-agents` 59).
  Bulk+official corroboration alone is near-worthless; stars filter is the
  gate that works.

## Thresholds and filter accounting (1,086 in-manifest enriched)

Pass: stars>=50, pushed>=2025-12-30 (maintained within 12 months), known
SPDX license (not null/NOASSERTION), not archived/fork, owner not in
farm set (21 owners with >=8 bulk-only entries), no x402, no dup.

| Disposition | Count |
|---|---|
| **Registered** | **611** (stars 91,776 down to 50; MIT 414, Apache-2.0 124, AGPL-3.0 37, GPL-3.0 18, other 18) |
| Already registered | 199 |
| Stale (pushed before 2025-12-30) | 124 |
| No known license | 67 |
| Below 50 stars | 59 |
| Star-velocity anomaly held (created >=2026-11-01, >1,000 stars) | 8 |
| x402 pay-per-call | 8 |
| Basename dup | 5 |
| Owner farm | 4 |
| Archived/fork | 1 |

Top registered: career-ops 91,776, LibreChat 48,774, drawdb 40,546 (AGPL
study-only), Anthropic-Cybersecurity-Skills 38,389, dbx 35,286, TREK 16,690
(AGPL), omniget 15,148 (GPL), nightingale 13,622, Windows-MCP 13,360,
GhidraMCP 12,437, mobile-mcp 11,707, DesktopCommanderMCP 10,736,
google-ads-meta-ads-mcp 9,904, AI-Infra-Guard 8,131, BrowserMCP/mcp 7,573.
Skills-text repos (Anthropic-Cybersecurity-Skills,
claude-code-ultimate-guide) need prompt-injection vet before any use.
Large catalog-only passers not in download batch (API size >300MB):
LibreChat, dbx, TREK, FinanceToolkit, microsoft/mcp.

## Remaining manifest / next queue

**~106,185 held** (106,796 - 611 registered): 276 enriched-and-rejected
above + ~105,909 unenriched, overwhelmingly single-source official-registry
entries. Next, in order:

1. Enrich stars 30-99 band (search bands 50..99 / 30..49 + category
   queries) — same thresholds, expect a few hundred more registrations.
2. Download next batch from the 583 catalog-only passers (stars order,
   size-checked; LibreChat/dbx/TREK need solo large-clone handling).
3. Activation vet for downloaded MCPs with keyless plausibility
   (Windows-MCP, GhidraMCP, mobile-mcp, DesktopCommanderMCP, BrowserMCP,
   open-webui/mcpo, modelcontextprotocol/java-sdk, google_workspace_mcp) —
   per-item, sandboxed, before any invocable flip.
4. Manual vet of 8 star-velocity anomalies; LICENSE-file check for the 67
   no-known-license enriched repos before any registration.
5. Do not bulk-register the remaining single-source remote-only endpoints
   without an enrichment pass; direct sample shows the unenriched pool is
   mostly 0-star.
