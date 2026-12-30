# KEYS — credential inventory (NO VALUES IN THIS FILE, EVER)

Owner Dà loses track of keys; this inventory is the map. Raw key values
never live in this repo/archive/chat/memory: GitHub secret scanning
auto-revokes many leaked keys, a private repo leak compromises every
account at once, and Muse Secure Vault values cannot be read back out.
Saving keys works via (a) Muse vault connectors per workspace, and
(b) the encrypted bundle `secrets/secrets.env.gpg` (see HANDOFF).

| Service | Purpose / tools unlocked | Stored where | Reconnect in another workspace | Cost | Rotate/manage |
|---|---|---|---|---|---|
| Sugra | 149 market/macro tools, hosted MCP | Muse vault connector `custom.sugra` (x-api-key, sugra.ai+mcp.sugra.ai) | credentials.request_api_access provider=sugra, Dà pastes key on secure card; or decrypt bundle → SUGRA_API_KEY | Free 50/day | app.sugra.ai |
| GitHub reppiks490 | This repo, Icarus repos, releases vault | Muse GitHub connector (App) | Connect GitHub, select repos; ignore cheeks102 | Free | github.com/settings |
| FMP | 28 finance tools | NOT YET — Dà free signup queue | vault connector custom.fmp or bundle FMP_API_KEY | Free | site dashboard |
| FactorWeave | 14 tools | NOT YET | bundle FACTORWEAVE_API_KEY | Free | site dashboard |
| Massive | 4 tools | NOT YET | bundle MASSIVE_API_KEY | Free | site dashboard |
| Firecrawl | 41 tools (3 already keyless) | NOT YET | bundle FIRECRAWL_API_KEY | Free tier | firecrawl.dev dashboard |
| Tavily | search (keyless 429'd) | NOT YET | bundle TAVILY_API_KEY | Free tier | tavily.com dashboard |
| TinyFish / Exa / TickerLayer / Nimble / Consensus | research/search gateways | NOT YET | bundle *_API_KEY | Free tiers | respective dashboards |
| Unusual Whales | options flow, ~100 tools | NOT YET — paid, hypothesis-gated | bundle UNUSUAL_WHALES_API_KEY | $150/mo | unusualwhales.com |
| SEC EDGAR identity | edgartools live filings | NOT A KEY — identity string "Name email" | bundle EDGAR_IDENTITY | Free | sec.gov |
| Databento / Alpaca / ccxt exchanges | market data / trading APIs | NOT CONNECTED — trading keys separately gated, never in bundle without Dà explicit order | vault only | Paid/varies | provider dashboards |

Rules: add a row when a key is created; record date + where stored;
rotate immediately if a value ever appears in chat/repo/logs; models
request keys via secure entry cards or bundle decrypt, never ask Dà to
paste in chat.

## Free key shopping list (prioritized)

Workflow for every row: Dà signs up → key goes into encrypted bundle
(`secrets/encrypt.sh`) via secure entry, never chat/KEYS.md → inventory
row above updated with date+storage → Muse wires connector/route →
tools flip invocable in registry. Raw values never in this file.

| # | Service | Signup | Free tier | Tools unlocked |
|---|---|---|---|---|
| 0 | Sugra ✅ DONE | app.sugra.ai/register | 50 req/day, no card | 149 (flipped) |
| 1 | FMP | site.financialmodelingprep.com | 250/day | 28 |
| 2 | FactorWeave | factorweave.com/?signup=1&cta=research_bottom (from Pocket phase2 records; REST free, MCP Hobby $19/mo) | 250 calls/day REST, no card | 14 |
| 3 | Massive (ex-Polygon) | massive.com/dashboard/keys | 5/min, no card | 4 |
| 4 | Firecrawl | firecrawl.dev/signup → /app/api-keys | 1,000 credits/mo | 41 (3 already keyless) |
| 5 | Tavily | app.tavily.com | 1,000/mo | search gateway |
| 6 | Exa | dashboard.exa.ai | $10 credits | search gateway |
| 7 | CoinGecko | coingecko.com/en/developers/dashboard (+ Add New Key; verified 2026-12-29) | Demo free: 10k credits/mo, 100/min, no card | 9 already keyless; key raises limits |
| 8 | Scite | scite.ai/pricing — verified: NO free API key; public Papers/Tallies keyless (1 already wired); REST key = Pro $40-50/mo, MCP credits Basic $12-20/mo | $0 public endpoints only | 1 keyless done; rest paid, hypothesis-gated |

Batch 1-4 in one sitting = 87 tools, $0.

## More free keys (verified sources, second wave)

**Only Dà's own keys, legitimately obtained from the provider.** Keys
leaked in other people's repos are never harvested or used — that's
credential theft, they get revoked, and using them breaks invocation
and trust. Every key below is free to get in Dà's own name.

| Service | Signup | Free tier | Why |
|---|---|---|---|
| Finnhub | finnhub.io/register | 60/min | stocks/forex/crypto/news data |
| Twelve Data | twelvedata.com/account | 800/day | market time series |
| Alpha Vantage | alphavantage.co/support/#api-key | 25/day | equities/FX/indicators |
| FRED | fred.stlouisfed.org | free | macro series (Sugra also covers) |
| BLS v2 | bls.gov registration | 500/day | labor statistics |
| Databento | databento.com signup | $125 signup credits | futures/market data (already activated in Pocket) |
| Groq | console.groq.com/keys | free, no card | fast LLM inference |
| OpenRouter | openrouter.ai/keys | :free models | multi-model LLM access |
| Google AI Studio | aistudio.google.com | Gemini free tier | LLM + embeddings |
| Hugging Face | huggingface.co/settings/tokens | token free; no free inference credit | models/datasets download (Pocket models) |

Same workflow: signup → encrypted bundle via secure entry → inventory
row → wire/flip invocable. Raw values never in this file.

## Credential audit 2026-12-29 (names only, no values read)

Master list: `Icarus-engine/config/credential_contract.json` (~95 names).
**Already owned via GitHub Actions secrets** (write-only there — to use
in Pocket bundle, Dà re-enters or rotates each into encrypted bundle):
Alpaca, Databento x4, Massive/Polygon, FMP, FRED, EODHD, Tiingo,
TwelveData, Alpha Vantage, Finnhub, Unusual Whales, Intrinio, Quiver,
TickStream/TD, Benzinga, CoinGlass, NewsAPI, Dynatrace,
Binance/Bybit/Coinbase/Kraken, TradeStation/TradingView/Tradovate/
Topstep/ProjectX/NinjaTrader, OpenAI/Anthropic/Gemini/Grok/HF, Icarus
internal tokens.

**URGENT:** both Icarus repos are PUBLIC and `AGENT_CREDENTIALS.md` sits
at public Icarus-engine root (content not opened in audit) — rotate
anything real ever committed there and delete the file; make repos
private. No hard-coded real literals found elsewhere except test
sentinels. Trading/broker keys remain separately gated: bundle only on
Dà explicit order, never for live orders by default.

**Shopping list correction:** FMP and Massive already owned — remove
from signup queue. Remaining true signups: Firecrawl, Tavily, Exa,
Groq, OpenRouter, BLS (+ FactorWeave/CoinGecko demo as listed).
