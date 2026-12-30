# Discovery broadening — MCP registries + awesome-lists (2026-12-30)

Scouted 2026-12-30 CST. **Registry READ-ONLY** (`index/catalog.sqlite` opened
`mode=ro`; 11,936 records at dedupe — it read 11,987 by report time from a
parallel lane, so parent should re-dedupe at registration). Nothing executed,
installed, or imported. Downloads are shallow quarantined clones
(`--depth 1 --no-tags --single-branch`, LFS smudge skipped, hooks path nulled)
in `references/downloads/<owner>-<repo>/`. Manifest:
`ultra/discovery-mcp-awesome-manifest.json` (108,823 entries, 54.8 MB compact
JSON; schema exactly `{name,url,source,category,description,popularity,
license,downloaded_path,size_bytes,blocker}`; `source` is `;`-joined provenance,
`popularity` is GitHub stars where enriched, else null).

## Headline counts

- Raw harvested: **133,533** entries → **109,255 unique** after cross-source
  merge (24,278 cross-source duplicates collapsed by GitHub owner/repo, else
  registry name).
- Already in Pocket registry: **411**; already in downloads/installed dirs:
  **21**. **New catalog: 108,823.**
- New by tier: downloaded top batch **29**; repo-backed cataloged-only
  **62,356**; remote-only hosted endpoints **45,333**; no-repo listings
  **1,105**.
- Cross-source corroboration: ≥2 sources **5,614**; ≥3 sources **1,493**
  (recommended first registration slice after the downloaded batch — the full
  108,823 would 10× Pocket and the official registry is heavily SEO/spam
  flooded, esp. `com.*` and auto-generated `io.github.*`).
- Disk: 69G free before and after (batch 292 MB).

## Sources

### Official MCP registry (registry.modelcontextprotocol.io) — exhaustive
`GET /v0/servers?limit=100&version=latest`, full cursor pagination
(parallelized over 24 constructed-cursor prefix ranges; ranges verified
gapless, deduped by name+version): **112,022 latest servers**, 65,236 with a
GitHub repository, 46,786 remote/package-only. 94,984 of the new catalog
entries carry this source (rest merged into awesome-sourced entries or already
in Pocket).

### Smithery — public listing only (API key blocker)
Registry API (`registry.smithery.ai` / `api.smithery.ai`) requires a bearer API
key (connection closed unauthenticated; docs confirm key required). Harvested
the public SSR listing page: **129 servers**, 94 new after merge. Full
~10k catalog needs a free Smithery API key (Dà signup) — blocker noted, not
worked around.

### Glama — public listing only (API key blocker)
Directory API `glama.ai/api/mcp/v1/servers` returned **401** (key required;
also carries an attribution/data-license requirement). Harvested public
listing page cards: **61 servers**, all 61 new after merge. Glama claims
157,074 indexed, mostly re-published official-registry + GitHub-scraped —
largely redundant with the exhaustive official pull above.

### mcp.so — sitemap counted, not cataloged (slug-only blocker)
No public API (robots blocks `/api/`). Sitemap lists **20,705 server slugs**
(21 pages, counted exhaustively) but slugs carry no repo/description, so
dedupe vs Pocket would be guesswork; not entered in the manifest. Detail-page
scraping 20k pages was not done. PulseMCP returned 403.

### Awesome-lists — 23 lists beyond already-harvested
Already in Pocket and excluded as sources: punkpeye/awesome-mcp-servers,
wilsonfreitas/awesome-quant, paperswithbacktest/awesome-systematic-trading,
awesomedata/awesome-public-datasets. Harvested (README GitHub links, bare +
markdown; TensorBlock via its `docs/*.md` category files):
wong2/awesome-mcp-servers 490, appcypher/awesome-mcp-servers 177,
TensorBlock/awesome-mcp-servers 12,340 (docs), MobinX/awesome-mcp-list 2,402,
AlexMili/Awesome-MCP 115, punkpeye/awesome-mcp-clients 80,
e2b-dev/awesome-ai-agents 116, e2b-dev/awesome-sdks-for-ai-agents 9,
hesreallyhim/awesome-claude-code 228, ComposioHQ/awesome-claude-skills 37,
VoltAgent/awesome-agent-skills 549, kyrolabs/awesome-langchain 210,
georgezouq/awesome-ai-in-finance 211, igorbarinov/awesome-data-engineering 168,
public-apis/public-apis 163, Hannibal046/Awesome-LLM 150,
Tensorchord/Awesome-LLMOps 455, steven2358/awesome-generative-ai 112,
vinta/awesome-python 574, awesome-selfhosted/awesome-selfhosted 1,134,
josephmisiti/awesome-machine-learning 904, sindresorhus/awesome 672.
Shubhamsaboo/awesome-llm-apps yielded 0 external repos (entries are internal
dirs — the list repo itself is cataloged). The 23 list repos themselves are
catalog entries (`source=awesome-list-self`).

Dedupe method: normalized GitHub owner/repo from registry `url`+`name`
(446 registry repos extracted — most Pocket records are tools/skills without
repo URLs, so name-only collisions beyond exact full-name match are possible;
parent re-dedupe advised), exact name match, and existing
`references/downloads/` + `references/installed/frontier/` dir names.

## Downloaded top batch: 29/29, 291.7 MB quarantined

Selection: cross-source count + category relevance (MCP/finance/data/search/
browser/memory) + GitHub stars/license/size enrichment (unauthenticated API,
~66 repos enriched). All permissive except study-only two noted.

| Repo | Stars | License | MB | Why |
|---|---|---|---|---|
| sindresorhus/awesome | 561,230 | CC0-1.0 | 0.5 | Meta-index of awesome-lists |
| awesome-selfhosted/awesome-selfhosted | 351,498 | CC-BY-SA-3.0 **study-only** | 0.5 | Self-hosted software index (license verified in tree) |
| VoltAgent/awesome-agent-skills | 38,721 | MIT | 0.6 | Agent skills index |
| apify/apify-mcp-server | 23,180 | MIT | 8.1 | Apify data extraction MCP (wave-3 deferred, now in) |
| lastmile-ai/mcp-agent | 8,614 | Apache-2.0 | 51.0 | MCP agent framework |
| 21st-dev/magic-mcp | 7,333 | ISC | 0.2 | UI component generation MCP |
| georgezouq/awesome-ai-in-finance | 6,862 | CC0-1.0 | 0.1 | AI-in-finance index |
| appcypher/awesome-mcp-servers | 5,871 | none **study-only** | 0.1 | MCP index, no LICENSE file |
| executeautomation/mcp-playwright | 5,685 | MIT | 60.4 | Playwright browser MCP |
| exa-labs/exa-mcp-server | 5,387 | MIT | 0.9 | Exa web search MCP (5 sources) |
| makenotion/notion-mcp-server | 4,764 | MIT | 3.1 | Official Notion MCP |
| cloudflare/mcp-server-cloudflare | 4,564 | Apache-2.0 | 13.2 | Cloudflare platform MCP (5 sources) |
| antvis/mcp-server-chart | 4,456 | MIT | 0.3 | Chart generation MCP (5 sources) |
| haris-musa/excel-mcp-server | 4,450 | MIT | 8.9 | Excel manipulation MCP (5 sources) |
| wong2/awesome-mcp-servers | 4,438 | MIT | 0.2 | MCP index |
| grafana/mcp-grafana | 3,830 | Apache-2.0 | 20.7 | Grafana observability MCP |
| supabase-community/supabase-mcp | 3,077 | Apache-2.0 | 4.6 | Supabase MCP |
| cocoindex-io/cocoindex-code | 3,030 | Apache-2.0 | 2.1 | Semantic code search MCP (5 sources) |
| tavily-ai/tavily-mcp | 2,555 | MIT | 9.3 | Tavily search MCP |
| financial-datasets/mcp-server | 2,349 | MIT | 0.1 | Financial statements/prices MCP (quant) |
| vshulcz/deja-vu | 2,057 | MIT | 55.7 | Coding-agent transcript memory (6 sources) |
| qdrant/mcp-server-qdrant | 1,593 | Apache-2.0 | 1.4 | Vector DB MCP |
| designcomputer/mysql_mcp_server | 1,430 | MIT | 0.3 | MySQL MCP |
| Continuum-AI-Corp/OrcaReplay | 1,252 | Apache-2.0 | 11.4 | MCP session replay/debug (6 sources) |
| mongodb-js/mongodb-mcp-server | 1,178 | Apache-2.0 | 12.1 | Official MongoDB MCP |
| neo4j-contrib/mcp-neo4j | 1,000 | MIT | 11.2 | Neo4j graph MCP |
| ZhuLinsen/alphasift | 857 | Apache-2.0 | 11.6 | Quant stock screening (quant) |
| taskade/mcp | 177 | MIT | 2.4 | Most-corroborated entry (8 sources) |
| coinpaprika/dexpaprika-mcp | 123 | MIT | 0.7 | On-chain DEX data MCP (5 sources, finance) |

Study-only in batch: awesome-selfhosted (CC-BY-SA-3.0), appcypher (no
license). All other 27 permissive with LICENSE file present in tree.
Harness/skill-text repos (awesome-agent-skills, deja-vu, mcp-agent) need
prompt-injection vet before activation, same as prior waves. MCP servers
that wrap paid/keyed APIs (Apify, Exa, Tavily, Notion, Cloudflare, Supabase,
financial-datasets) will need Dà keys at activation, not download.

## Blockers / next queue

- Smithery full catalog: free API key required. Glama full catalog: API key +
  attribution license. mcp.so: slug-only sitemap (20,705) or 20k detail-page
  scrape. PulseMCP: 403.
- Registration recommendation: downloaded 29 first, then cross-source ≥3
  (1,493), then finance/data/search/database categories; remote-only 45,333
  are connect-after-auth endpoints, register as remote kind only if wanted —
  do not bulk-register the full 108,823 without a spam/quality pass.
- Deferred download candidates (enriched, not cloned): ClickHouse/loom
  (7 sources but ~1 GB GitHub size), MervinPraison/PraisonAI (172 MB),
  lutzroeder/netron (108 MB), hpcaitech/ColossalAI (71 MB),
  isaacwasserman/mcp-snowflake-server (GPL-3.0 study-only),
  jjsantos01/qgis_mcp (no license), comet-ml/opik-mcp, zenml-io/mcp-zenml,
  domdomegg/airtable-mcp-server, MarkusPfundstein/mcp-obsidian,
  mcpjungle/MCPJungle, QuantGeekDev/docker-mcp.
- Marquee MCP repos in none of the harvested sources and not in Pocket
  (official entries are remote-only or under other repo URLs):
  awslabs/mcp (10,085★ Apache-2.0), stripe/agent-toolkit (2,179★ MIT),
  docker/mcp-gateway (1,673★ MIT), langchain-ai/langchain-mcp-adapters —
  parent may add manually; not in manifest (out-of-source).
