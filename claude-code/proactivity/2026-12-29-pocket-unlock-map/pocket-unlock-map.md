# Pocket unlock map — the 2,786 blocked tools

Built 2026-12-29 evening from `~/workspace/pocket-to-infinity/references/tool-lead-invoke-map.json`
(88 gateways; 50 gateways account for all 2,786 connect/API-key-blocked tools).

## Plain version

The raw count is misleading. The biggest unlocks are media and dev platforms, not Icarus.
Only **543 of 2,786 (19.5%)** are finance/market-data or research/web-data tools.
The single best Icarus-relevant unlock is **Sugra API: 149 tools, free API key** —
markets/macro primary-source data (central banks, statistics offices, regulators)
behind a hosted MCP/API. Everything else Icarus-relevant is paid or smaller.

## Where the 2,786 actually sit

| Bucket | Tools | Share |
|---|---:|---:|
| Media / design generation | 1,097 | 39.4% |
| Dev / deploy / data infra | 624 | 22.4% |
| Productivity / storage / comms | 369 | 13.2% |
| Finance / market data | 342 | 12.3% |
| Research / web data | 201 | 7.2% |
| Other platforms | 153 | 5.5% |

Top 5 gateways alone = 1,224 tools (43.9%), but four of the five
(Magnific 345, Vercel 319, Higgsfield 221, Linear 190) do nothing for Icarus.
Top 10 = 1,722 (61.8%); top 20 = 2,225 (79.9%).

## Icarus-relevant shortlist (finance + research = 543)

| Gateway | Tools | Blocker |
|---|---:|---|
| Sugra API | 149 | Free API key / OAuth (hosted MCP) |
| Unusual Whales | 100 | API key + paid plan |
| Scite | 50 | Account/API key + subscription |
| Firecrawl | 44 | API key |
| TinyFish | 35 | API key/account |
| Nimble | 29 | API key/account |
| FMP (Financial Modeling Prep) | 28 | API key |
| Consensus | 26 | Account/subscription |
| Zacks Financial Data | 23 | Data subscription/API access |
| FactorWeave | 14 | API key (Hobby+ for MCP; some free endpoints) |
| CoinGecko | 13 | Demo/Pro API key |
| TickerLayer | 11 | API key or OAuth |
| Olostep | 8 | API key/account |
| Tavily | 5 | API key |
| Exa | 4 | API key |
| Massive (Polygon) | 4 | API key + plan |

## Recommendation

Don't chase the 2,786 raw number — 80% of it is media/dev/productivity unlocks
that don't move Icarus. Two levers actually matter:

1. **Vet-activation wave** on already-downloaded Icarus repos
   (vectorbt, nautilus_trader, ccxt, OpenBB, edgartools) — no new accounts, no spend.
2. **Sugra free key** — one free credential unlocks the largest Icarus-relevant
   gateway (149) and gives primary-source macro/market data for intake and
   evaluator work. Unusual Whales (100) is the paid follow-up if options-flow
   data earns its place.

Sources: Pocket invoke map (local, generated 2026-12-29); Sugra MCP docs
(https://docs.sugra.ai/doc-2263382) and sugra-api-mcp README
(https://github.com/Sugra-Systems/sugra-api-mcp) for the free-key/hosted-MCP facts.
Counts are catalog tool records per gateway, not distinct capabilities —
the same snapshot-vs-real caution applies until each gateway is wired and smoke-tested.
