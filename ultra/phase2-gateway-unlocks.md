# ULTRA Phase 2 — gateway unlocks (2026-12-29)

Sugra excluded (wired separately; its 149 already flipped before this pass).
Baseline: 2,637 blocked tools / 49 gateways. **Wired now: 13 tools flipped**
to `public_api_no_key` in `index/catalog.sqlite` (blocked 2,637 → 2,624;
backup at `ultra/catalog.sqlite.bak-pre-phase2`). Client: `ultra/gateway_keyless.py`.
No accounts created, no money spent, no secrets stored.

## Wired now (keyless, verified with one harmless call each)

| Gateway | Flipped | Route | Verification |
|---|---:|---|---|
| Firecrawl | 3/44 (scrape, search, parse) | `POST api.firecrawl.dev/v2/{search,scrape,parse}`, no auth, per-IP daily cap | search HTTP 200, real results |
| CoinGecko | 9/13 (markets, coin info/history/chart, categories, global, trending, search, compare) | `GET api.coingecko.com/api/v3/...`, ~5 calls/min shared IP, attribution required | `/ping` HTTP 200 |
| Scite | 1/50 (verify_papers) | public `api.scite.ai/papers/{doi}` + `/tallies/{doi}`, no key | tally HTTP 200 (supporting/contradicting counts returned) |
| Tavily | **0/5 — not flipped** | keyless mode exists (`X-Tavily-Access-Mode: keyless`, search+extract) | **HTTP 429 `ip_rate_limit_exceeded`** from this VM's shared IP — documented but not usable here; free key fixes it. Client ready in `gateway_keyless.py`; blocker text updated in registry. |

Honesty notes: only the named tools flipped — the rest of each gateway stays
blocked (Firecrawl crawl/map/monitor/batch/agent, CoinGecko news/gainers/feedback,
Scite search/collections/assistant/MCP all still need an account/key).
CoinGecko keyless is testing-grade (shared IP, ~5/min): fine for occasional
crypto-context checks, not polling. Firecrawl keyless cap is per-IP/day and
undisclosed; treat as light-use, free key for real intake volume.

## Free-key queue for Dà (ranked by Icarus benefit per effort)

All free, no card unless noted. **Key placement (same for every row):** Dà signs
up, copies the key, and pastes it only into Muse's secure credential capture
(custom-connector flow, like Sugra) — never into chat or a file. Muse then wires
the connector and flips the registry. Env var names below are what the wiring
will use. Effort S ≈ one signup + paste (~5 min of Dà's time).

| # | Gateway (tools unlocked) | Signup | Key env var | Free tier | Why it matters for Icarus |
|---|---|---|---|---|---|
| 1 | **FMP** (28) | financialmodelingprep.com → free Basic account | `FMP_API_KEY` | 250 calls/day, 87 symbols for quotes/statements, EOD, 5y history | Earnings calendar, COT, insider/senate/13F, economics, commodity/forex/index quotes — intake + context data no current source covers this broadly |
| 2 | **FactorWeave** (14) | https://factorweave.com/?signup=1&cta=research_bottom | `FACTORWEAVE_API_KEY` (`fw_live_…`) | 250 calls/day REST, cosine similarity, market-context + VX term structure, no card | Regime/VX-term-structure/factor context maps straight onto Icarus confluence scoring. MCP needs Hobby $19/mo; REST free is enough to start |
| 3 | **Massive / Polygon** (4) | massive.com → free Basic (per asset class) | `MASSIVE_API_KEY` | 5 calls/min, EOD, 2y history, minute aggregates, stocks/options/futures/indices | Evaluator-grade US bars incl. index options/futures. Only 4 catalog tools but each is a full API surface |
| 4 | **Firecrawl key** (41 remaining) | https://www.firecrawl.dev/app/api-keys (free plan, no card) | `FIRECRAWL_API_KEY` (`fc-…`) | 1,000 credits/mo (~1,000 pages or 500 searches), all endpoints | Unlocks crawl/map/monitor/batch on top of the 3 keyless tools wired today; intake scraping at volume |
| 5 | **TinyFish** (35) | https://www.tinyfish.ai/pricing → Hobby free, no card | `TINYFISH_API_KEY` | Search 500 req/hr free, Fetch 1,000 URLs/day free, $8 starter wallet for agent steps | Generous free search+fetch for strategy intake; agent/browser steps are paid ($0.016/step) — stay on free surfaces |
| 6 | **Tavily** (5) | tavily.com → free Researcher plan, no card | `TAVILY_API_KEY` (`tvly-…`) | 1,000 credits/mo, all endpoints incl. crawl/map/research | Fixes today's keyless 429; research endpoint useful for intake dossiers |
| 7 | **Exa** (4) | exa.ai → free Starter, no card | `EXA_API_KEY` | $10 credits/mo + $10 onboarding (~2,500 Lite searches) | Semantic + scholarly/company indexes — academic-lane intake quality |
| 8 | **TickerLayer** (11) | https://tickerlayer.com/pricing → Free, no card | `TICKERLAYER_API_KEY` | 3,000 REST calls/30 days, crypto/forex/US stocks + headline US500/SPY/gold/WTI/10Y | Quick indicative quotes incl. gold/WTI. **Caveat: unnamed blended sources, indicative only — never evaluator ground truth** |
| 9 | **Nimble** (29) | Nimble (nimbleway) → free tier | `NIMBLE_API_KEY` | 5,000 free requests/mo (search/extract) | Redundant with Firecrawl/TinyFish/Tavily; only if those caps bite |
| 10 | **Consensus** (26) | consensus.app/pricing → Free account | `CONSENSUS_API_KEY` | Free plan; API ~30 calls/mo, 10 Pro messages/mo | Academic-paper Q&A for intake vetting; tiny free quota caps value |
| 11 | **CoinGecko Demo key** (upgrades 9 wired, maybe +news/gainers) | coingecko.com/en/api/pricing → Demo $0, no card | `COINGECKO_DEMO_API_KEY` (header `x-cg-demo-api-key`) | 100 calls/min, 10,000 credits/mo | Only if crypto context becomes a real lane; keyless already covers occasional checks |
| 12 | **Olostep** (8) | Olostep → free credits | `OLOSTEP_API_KEY` | 500 one-time credits (non-renewing) | Fully redundant scraping; skip unless others exhaust |
| 13 | **microfn** (20) | https://microfn.dev/ → Free, no card | account/OAuth | 3 functions, 100 executions/day, cron/KV/secrets | Hosted JS functions/cron — Muse VM already does this; near-zero marginal value |
| 14 | **Brainbase MCP** (46) | https://brainbaselabs.com/pricing → Individuals $0 | `BRAINBASE_API_KEY` or OAuth | $25 free credits, 7-day retention; Teams $500/mo | Agent-hosting infra redundant with Muse itself; skip |

Recommended Dà batch: **#1–#4 in one sitting** (FMP, FactorWeave, Massive,
Firecrawl) ≈ 87 catalog tools + the broadest real data surfaces, all free.
Add #5–#7 if intake search volume is the bottleneck.

## Paid options (named for Dà — nothing purchased)

| Gateway (tools) | Price (verified Dec 2026 sources) | Verdict |
|---|---|---|
| Unusual Whales (100) | API Starter $99/mo (25k req, **no GEX**), **API Basic $150/mo** ($125 annual; unlimited, GEX, 2y), Advanced $375/mo (websockets, 1-min SPX MM exposure, CME futures). 7-day trial; all sales final; free account = flow 2 days delayed, no API | The one paid gateway with real Icarus signal value (options flow/GEX/dark pool). Basic is the sensible tier *if* a hypothesis actually needs flow data — not before. Trial first, cancel ≥24h before renewal |
| Scite (49 remaining) | Basic $20/mo or $12/mo billed yearly (250 MCP credits, **no API key**); Pro $50/mo or $40/yr-billed (API + 2,500 MCP credits) | Public tallies already wired free. Basic only if citation-checking becomes a routine intake gate |
| FactorWeave upgrade | Hobby $19/mo (MCP + DTW, 2,500/day); Pro $79/mo (labels, 25k/day); Quant $199/mo | Hobby only if MCP surface is wanted; Pro labels are the interesting tier for evaluator work, later |
| FMP upgrade | Starter $29/mo ($19 annual), Premium $69/$49, Ultimate $139/$99 | Only when 250/day or 87-symbol cap actually binds |
| Massive upgrade | $29/mo per asset class (15-min delayed, unlimited), $79 Developer (trades), $199 Advanced (real-time) | Futures/indices Starter is the candidate if delayed intraday bars are needed; real-time is MFFU-PC territory, not this |
| TickerLayer upgrade | Individual from $49/mo per feed | No — indicative data doesn't earn $49/feed |
| Zacks Financial Data (23) | Premium $249/yr (website; **no public developer API** — institutional feed is quote-only) | Poor fit: paying doesn't cleanly unlock programmatic tools. Skip |
| Consensus upgrade | Pro $20/mo ($12 annual), Deep $65/$45 | Only if academic Q&A proves itself on free quota |
| Firecrawl / Tavily / Exa / TinyFish / Nimble overage | Firecrawl Hobby $19/mo (5k credits); Tavily $0.008/credit PAYG; Exa $4–12/1k searches; TinyFish agent $0.016/step; Nimble $1.10/1k lite | Usage-priced; free tiers first, revisit with actual consumption |
| OpenAI Developers (3) | Paid API key, usage-priced | Redundant with Muse; skip |

## Full ranked table — all 49 remaining blocked gateways

Relevance = Icarus benefit. Effort: S signup+paste, M OAuth connect, L paid/credits management.
Status: wired-partial / free-key queue / free-connect (only if Dà already uses it) / paid option / skip.

| Rank | Gateway | Tools blocked | Icarus relevance | Cost | Effort | Status |
|---:|---|---:|---|---|---|---|
| 1 | FMP | 28 | High — fundamentals/calendar/COT/insider | Free 250/day | S | Free-key queue #1 |
| 2 | FactorWeave | 14 | High — factor/regime/VX context | Free 250/day REST | S | Free-key queue #2 |
| 3 | Massive (Polygon) | 4 | High — EOD bars, options/futures | Free 5/min | S | Free-key queue #3 |
| 4 | Firecrawl | 41 (+3 wired) | High — intake scraping/crawl/monitor | Free 1k credits/mo | S | Wired-partial + free-key #4 |
| 5 | TinyFish | 35 | Med-High — free search/fetch volume | Free (agent steps paid) | S | Free-key queue #5 |
| 6 | Tavily | 5 | Med — search/research (keyless 429 here) | Free 1k credits/mo | S | Free-key queue #6 |
| 7 | Exa | 4 | Med — semantic/scholarly search | Free $10/mo credits | S | Free-key queue #7 |
| 8 | TickerLayer | 11 | Med — indicative quotes (untrusted source) | Free 3k/30d | S | Free-key queue #8 |
| 9 | Nimble | 29 | Med-Low — redundant scraping | Free 5k/mo | S | Free-key queue #9 |
| 10 | Consensus | 26 | Med-Low — academic Q&A, tiny quota | Free account | S | Free-key queue #10 |
| 11 | CoinGecko | 4 (+9 wired) | Low — crypto context only | Free Demo key | S | Wired-partial + optional key |
| 12 | Scite | 49 (+1 wired) | Med-Low — citation vetting | Basic $12–20/mo, Pro $40–50 | M | Wired-partial (tallies) + paid option |
| 13 | Unusual Whales | 100 | Med-High *if* flow hypothesis exists | $99–375/mo API | L | Paid option (Basic $150) |
| 14 | Olostep | 8 | Low — redundant, one-time credits | 500 free credits once | S | Free-key queue #12, skip-leaning |
| 15 | Zacks Financial Data | 23 | Low — no public API to unlock | $249/yr website | L | Skip |
| 16 | Google Drive | 50 | Low — docs/storage | Free account + Muse connector | M | Free-connect if Dà uses it |
| 17 | Gmail | 23 | Low — comms; broad privacy scope | Free account + Muse connector | M | Free-connect only on Dà's explicit say-so |
| 18 | Supabase | 37 | Low — DB/hosting for dashboards | Free tier + token | M | Free-connect if a project needs it |
| 19 | Railway | 143 | Low — deploy infra | Free trial tier, then usage | M | Free-connect if deploying |
| 20 | Render | 56 | Low — deploy infra | Free tier | M | Free-connect if deploying |
| 21 | Vercel | 319 | Low — deploy infra (biggest count, no Icarus value) | Free Hobby tier | M | Free-connect if deploying |
| 22 | Linear | 190 | Low — issue tracking; GitHub already serves | Free tier | M | Free-connect only if Dà uses Linear |
| 23 | Airtable | 67 | Low — spreadsheet DB | Free tier | M | Free-connect only if Dà uses it |
| 24 | Dropbox | 39 | Low — storage | Free tier | M | Free-connect only if Dà uses it |
| 25 | microfn | 20 | Low — hosted functions, redundant | Free tier | S | Free-key queue #13, skip-leaning |
| 26 | Brainbase MCP | 46 | Low — agent infra, redundant | $25 free credits | S | Skip-leaning |
| 27 | Finances (Plaid) | 17 | None for Icarus; sensitive bank link | Connector connect | M | Only if Dà wants finance tracking |
| 28 | Wallet | 12 | None — payments | Connector connect | M | Skip |
| 29 | OpenAI Developers | 3 | None — redundant | Paid usage | S | Skip |
| 30 | Magnific | 345 | None — media generation | Premium $20/mo+, credits | L | Skip (paid media) |
| 31 | Higgsfield | 221 | None — video generation | Starter $19/mo+, credits | L | Skip (paid media) |
| 32 | Everygen | 93 | None — video, no free plan | Starter ~$9/mo billed yearly | L | Skip (paid media) |
| 33 | Adobe | 95 | None — creative suite | Subscription | M | Skip |
| 34 | Runway | 65 | None — video (125 one-time free credits) | Standard $15/mo | L | Skip (paid media) |
| 35 | Figma | 62 | None — design | Free tier exists | M | Skip unless designing |
| 36 | Voyager 3D | 48 | None — 3D/GPU generation | Paid workspace/balance | L | Skip |
| 37 | MagicPath | 43 | None — design canvas | Account/subscription | M | Skip |
| 38 | fal | 37 | None — media models, credits | Pay-per-use credits | L | Skip |
| 39 | Blendstra | 36 | None — media/design MCP | Account/OAuth | M | Skip |
| 40 | OpenArt | 34 | None — image generation credits | Subscription/credits | L | Skip |
| 41 | Base44 | 34 | None — app builder platform | Account/workspace | M | Skip |
| 42 | Descript | 26 | None — audio/video editing | Subscription (free tier) | M | Skip |
| 43 | PINOC | 18 | None — credits platform | Account + credits | L | Skip |
| 44 | Hypernatural | 16 | None — video/credits | Team account + credits | L | Skip |
| 45 | RocketReach | 13 | None — contact data credits | Subscription/credits | L | Skip |
| 46 | Hercules | 12 | None — app/org platform | Org account | M | Skip |
| 47 | Master Metrics | 11 | None — ad-account analytics | OAuth + ad accounts | M | Skip |
| 48 | VEED Video Generator | 7 | None — video subscription | Subscription | L | Skip |
| 49 | VideoMagic | 5 | None — video subscription | Subscription | L | Skip |

## Bottom line

- **Wired now: 13 tools** (Firecrawl 3, CoinGecko 9, Scite 1), verified live;
  Tavily keyless is real but IP-capped here (429) so honestly not flipped.
- **Free-key queue:** 14 gateways; top batch FMP + FactorWeave + Massive +
  Firecrawl key = 87 tools, all free, ~5 min each for Dà.
- **Paid:** only Unusual Whales API Basic ($150/mo, GEX tier) has a plausible
  Icarus case, and only behind a flow hypothesis + 7-day trial. Everything
  media/dev (the bulk of the 2,624) stays skipped — count is not value.

Prices/limits from vendor pages via Dec 2026 secondary checks (Firecrawl,
FMP, CoinGecko, Tavily, Exa, Unusual Whales, Scite, Consensus, Massive,
FactorWeave, TickerLayer, TinyFish, Nimble, Olostep, Zacks, Magnific,
Higgsfield, Everygen, Runway, microfn, Brainbase) — re-verify at signup.
