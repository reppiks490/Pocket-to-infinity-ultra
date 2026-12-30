# MCP registration wave 2 — spam-filtered corroborated slice (2026-12-30)

Lane 2, Dà approve-all. Script `ultra/mcp_registration_wave2.py`, manifest
`ultra/mcp-registration-wave2-manifest.json`. Nothing executed/installed/imported;
downloads shallow quarantined (`--depth 1 --no-tags --single-branch`, LFS smudge
skipped, hooks path nulled) in `references/downloads/`. Repo NOT pushed
(coordinator pushes once).

## Headline

- Pocket **15,183 -> 15,717 records** (+534, idx **15184-15717**; 335 kind=mcp,
  199 kind=frontier). Invocable **2,310 -> 2,310 (unchanged, honest)** — none
  keyless-verified; 29 `downloaded_quarantined_pending_vet_activation`,
  505 `known_oss_package_or_mcp_server_downloadable`, blocker on every record:
  activation vet + LICENSE verification pending, provider API key/OAuth may be
  required if it wraps a third-party service.
- Downloaded top batch **29/30, 0.338 GB** quarantined. 1 failure:
  `connerlambden/helium-mcp` clone auth prompt = repo gone/private; registered
  catalog-only with that exact note in blocker.
- Disk **66G free** of 150G after (40G guardrail not approached).
- Registry single-writer: backup `ultra/catalog-pre-mcp-wave2-backup.sqlite`,
  `BEGIN IMMEDIATE`, dedupe inside transaction (0 dup in txn), idx from
  in-txn max. Verified post-commit + `pocket.py search sec-edgar-mcp` hits
  idx 15628 downloaded_quarantined.

## Spam filter (harvested reviewed = 108,823 manifest entries)

Wave 1 already took corroboration >=3 (1,493) + downloaded batch (1,504 total).
This wave reviewed the rest by corroboration tier:

| Tier | Count | Disposition |
|---|---|---|
| Single-source (corr=1) | 103,209 | HELD — no corroboration; official-registry SEO/remote flood lives here |
| Corr=2, bulk-scraper-only overlap | 3,552 | HELD — TensorBlock (12,340) / MobinX (2,402) mirror the official registry, so bulk+official or bulk+bulk is NOT independent corroboration. Owner farms concentrate here: `gewenbo01-debug` 116 x402 entries, `mambalabsdev` 127, `daedalus` 44 in corr=2 pool |
| Corr=2, curated overlap | 569 | Reviewed in detail (curated awesome-list + official/curated/bulk, or Smithery/Glama listing + official) |

Curated slice 569 filtered out 35:
- 6 exact dup vs registry (the wave-1 downloaded six: awesome-selfhosted,
  mcp-agent, awesome-ai-in-finance, notion-mcp-server, supabase-mcp,
  mcp-server-qdrant)
- 16 substantive basename dup already in Pocket under short name (jax,
  transformers, llama.cpp, markitdown, promptfoo, wandb, streamlit,
  statsmodels, scikit-image, posthog, stable-baselines3, pytesseract,
  mcp-server-axiom, e2e, tesseract, agent-reach)
- 11 no real repo (Smithery listing URL only, incl. 7-entry `sidneybissoli`
  series) — fails real-repo requirement
- 2 x402 pay-per-call monetization (`CentQuery/centquery-mcp`,
  `officialzeroxyz/zero-plugins`)

**Registered 534.** Stars/maintained enrichment exists for only 61 manifest
entries (unauthenticated GitHub API in wave 1), so this wave's quality signal
is independent curated-list overlap + real GitHub repo, not stars — stated
plainly rather than fabricated.

## Downloaded top 30 (scored: finance/data/search relevance + official overlap)

29 ok: TickDB marketdata, Financial-Modeling-Prep-MCP, livetennisapi-mcp,
alpha_vantage_mcp, sec-edgar-mcp, financial-reports-mcp, tradememory-protocol,
bitra, crypto-indicators-mcp, fred-mcp-server, mq-bridge, maverick-mcp,
zipline, twelvedata/mcp, futuresearch-python, FirstData,
orionbelt-semantic-layer, alibaba/zvec, df-mcp, datasinking, OpenChainBench
(96.8MB, largest), Krexa skills, sofya-mcp, bargo-free-api-packages,
ironflowsh/mcp, QuantConnect/mcp-server, ai-skills, thingery, changedon.
Skills-text repos (Krexa, ai-skills) need prompt-injection vet before any use.
Finance MCPs will need provider keys at activation (Alpha Vantage, FMP,
TwelveData, TickDB, FRED likely keyed; SEC EDGAR keyless-plausible but NOT
verified — not flipped).

## Remaining manifest

**106,796 held**: 103,209 single-source + 3,552 bulk-only corr=2 + 35 filtered.
Next slice requires GitHub stars/maintained/archived enrichment of the
bulk+official pool (authenticated API or batched unauthenticated within rate
limits) with owner-farm caps (exclude owners with >=8 near-identical entries,
all x402), then register only stars/maintained-passing entries. Do not
bulk-register single-source remote-only endpoints (45,333 in manifest) without
that pass.
