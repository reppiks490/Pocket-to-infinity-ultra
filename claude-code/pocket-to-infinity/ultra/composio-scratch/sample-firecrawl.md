# Firecrawl

```json
{
  "name": "Firecrawl",
  "slug": "firecrawl",
  "url": "https://composio.dev/toolkits/firecrawl",
  "markdown_url": "https://composio.dev/toolkits/firecrawl.md",
  "logo_url": "https://logos.composio.dev/api/firecrawl",
  "categories": [
    "data & analytics"
  ],
  "is_composio_managed": false,
  "updated_at": "2026-12-29T07:17:24.965Z"
}
```

![Firecrawl logo](https://logos.composio.dev/api/firecrawl)

## Description

Securely connect your AI agents and chatbots (Claude, ChatGPT, Cursor, etc) with Firecrawl MCP or direct API to crawl websites, extract structured data, index web content, and analyze online sources through natural language.

Setup guide and examples: [Firecrawl + Composio integration guide](https://www.firecrawl.dev/integrations/composio)

## Summary

Firecrawl is a data connector that gives AI agents the live web and Firecrawl Alexandria through one API.

## Categories

- data & analytics

## Toolkit Details

- Tools: 265

## Images

- Logo: https://logos.composio.dev/api/firecrawl

## Authentication

- **Api Key**
  - Type: `api_key`
  - Description: Api Key authentication for Firecrawl.
  - Setup:
    - Configure Api Key credentials for Firecrawl.
    - Use the credentials when creating an auth config in Composio.

## Suggested Prompts

- Extract all product prices from this e-commerce site
- Crawl competitor blogs for latest article summaries
- Map all subpages linked from homepage URL
- Search for recent news articles about AI trends

## Supported Tools

| Tool slug | Name | Description |
|---|---|---|
| `FIRECRAWL_AGENT_CANCEL` | Cancel an agent job | Cancels an in-progress agent job by its ID. Returns a success boolean when the cancellation request succeeds. |
| `FIRECRAWL_APOLLO_COMPANIES_BULK_ENRICH` | Bulk company enrichment with apollo | Enrich up to ten companies in one call, billed 30 Firecrawl credits per matched company; unmatched records are free. |
| `FIRECRAWL_APOLLO_COMPANIES_ENRICH` | Company enrichment with apollo | Use when you have a domain or LinkedIn company URL and need the company behind it. For a company you can only name, search first. |
| `FIRECRAWL_APOLLO_COMPANIES_INFO` | Complete company information with apollo | Look up a company by its Apollo ID; use companies/enrich when you have a domain instead. |
| `FIRECRAWL_APOLLO_COMPANIES_JOB_POSTINGS` | Company job postings with apollo | Find current hiring activity at a known company. Each requested page costs 30 Firecrawl credits. |
| `FIRECRAWL_APOLLO_COMPANIES_NEWS` | Company news search with apollo | Find news about known Apollo companies, optionally filtered by category and dates. Each requested page costs 30 Firecrawl credits. |
| `FIRECRAWL_APOLLO_COMPANIES_SEARCH` | Company search with apollo | Search Apollo companies by name or description, employee count, location, and technology. Results are billed per page. |
| `FIRECRAWL_APOLLO_PEOPLE_BULK_MATCH` | Bulk people enrichment with apollo | Enrich up to ten identified people in one call, billed 30 Firecrawl credits per matched person; unmatched records are free. |
| `FIRECRAWL_APOLLO_PEOPLE_INFO` | Complete person information with apollo | Retrieve a known Apollo person by ID. Use people/match to unlock contact information. |
| `FIRECRAWL_APOLLO_PEOPLE_MATCH` | Person match with apollo | Use to resolve one person you have already found. Prefer the id from people/search, then a LinkedIn URL, then email; a bare name needs a domain beside it or it will match the wrong person. |
| `FIRECRAWL_ASK_SUPPORT_AGENT` | Ask support agent | Diagnose Firecrawl job, account, and API usage issues with an AI support agent. Returns a diagnosis and recommended fix, with optional machine-readable fix parameters, validation results, or requests for additional information. |
| `FIRECRAWL_BATCH_SCRAPE` | Batch scrape multiple URLs | Start a batch scrape job for multiple URLs with concurrent processing, customizable formats and content filtering. Returns a job ID and status URL for checking progress or retrieving results. |
| `FIRECRAWL_BATCH_SCRAPE_CANCEL` | Cancel a batch scrape job | Tool to cancel a running batch scrape job using its unique identifier. Use when you need to terminate an in-progress batch scrape operation. |
| `FIRECRAWL_BATCH_SCRAPE_GET` | Get batch scrape status | Retrieves the current status, progress and a page of results for a batch scrape job by ID. The response may include a next URL for additional results. |
| `FIRECRAWL_BATCH_SCRAPE_GET_ERRORS` | Get errors from batch scrape job | Tool to retrieve error details from a batch scrape job, including failed URLs and URLs blocked by robots.txt. Use when you need to debug or understand why certain pages failed to scrape in a batch operation. |
| `FIRECRAWL_BENZINGA_CALENDAR_CONSENSUS_RATINGS` | Consensus ratings with benzinga | Use for where analysts stand in aggregate right now on one company. For the individual changes that moved the consensus, use calendar/ratings instead. |
| `FIRECRAWL_BENZINGA_CALENDAR_MERGERS_ACQUISITIONS` | Mergers and acquisitions with benzinga | Use for who is buying whom, at what price, and whether the deal is pending or closed. For the coverage and commentary around a deal use news/search. |
| `FIRECRAWL_BENZINGA_CALENDAR_RATINGS` | Analyst ratings with benzinga | Use for how analysts have moved on a stock: upgrades, downgrades, initiations and target changes. Filter by parameters[analyst_id] or parameters[firm_id] to follow one analyst or firm. It carries the ratings, not the reasoning behind them. |
| `FIRECRAWL_BENZINGA_CALENDAR_RATINGS_ANALYSTS` | Analyst roster with benzinga | Use to resolve an analyst by name, or to judge how accurate a particular analyst has been, and to get the id you then pass to calendar/ratings as parameters[analyst_id]. For the ratings themselves use calendar/ratings; for the list of firms rather than people use calendar/ratings-firms. |
| `FIRECRAWL_BENZINGA_CALENDAR_RATINGS_FIRMS` | Research firms with benzinga | Use to enumerate the covering firms or to turn a firm name into the id that calendar/ratings filters on as parameters[firm_id]. For an individual analyst and their track record use calendar/ratings-analysts; for the ratings themselves use calendar/ratings. |
| `FIRECRAWL_BENZINGA_CALENDAR_REMOVED` | Removed calendar events with benzinga | Use when you keep a copy of the ratings or M&A calendar and need to know which previously returned events have since been withdrawn, which Schedule C.10 requires you to act on. It answers only what disappeared; for the events themselves use calendar/ratings or calendar/mergers-acquisitions. |
| `FIRECRAWL_BENZINGA_NEWS_PRESS_RELEASES` | Press releases with benzinga | Use this for company-issued announcements as distributed over the wires (PRNewswire, Globe Newswire, Business Wire, ACCESS Newswire, Newsfile), the primary-source wording behind a story. For Benzinga editorial coverage and the wider newswire use news/search, and for the one-line explanation of a price move use news/wiims. |
| `FIRECRAWL_BENZINGA_NEWS_REMOVED` | Removed news with benzinga | Use this when you keep a copy of Benzinga news and need to know which stories have been withdrawn so you can delete them, which Schedule C.10 requires. It never returns story content; for the stories themselves use news/search. |
| `FIRECRAWL_BENZINGA_NEWS_SEARCH` | News search with benzinga | Use for what was reported about a company or subject, and when. Scope it to tickers or a date range: unscoped it returns the whole newswire. For the analyst reaction to a story use calendar/ratings. |
| `FIRECRAWL_BENZINGA_NEWS_WIIMS` | Why Is It Moving with benzinga | Use this to answer why a stock moved: WIIMs are the short attributed explanations Benzinga files against a ticker's price action. For the underlying coverage use news/search, and for the company's own announcement use news/press-releases. |
| `FIRECRAWL_BENZINGA_SIGNALS_OPTIONS_ACTIVITY` | Unusual options activity with benzinga | Use for positioning: large directional bets before a catalyst. It reports orders, not outcomes, and a sweep filled at or above the ask (execution_estimate) is a stronger signal than one at the midpoint. |
| `FIRECRAWL_CRAWL` | Start a web crawl | Initiates a Firecrawl web crawl from a given URL, applying various filtering and content extraction rules, and polls until the job is complete; ensure the URL is accessible and any regex patterns for paths are valid. |
| `FIRECRAWL_CRAWL_CANCEL` | Cancel a crawl job | Cancels an active or queued web crawl job using its ID; attempting to cancel completed, failed, or previously canceled jobs will not change their state. |
| `FIRECRAWL_CRAWL_DELETE` | Cancel a crawl job | Tool to cancel a running crawl job by its ID. Use when you need to stop an active crawl operation. The API returns a status of 'cancelled' upon successful cancellation. |
| `FIRECRAWL_CRAWL_GET` | Get crawl job status | Retrieves a Firecrawl crawl job's status, progress metrics, credits used and a page of crawled data. The response may include a next URL for additional results. |
| `FIRECRAWL_CRAWL_GET_ERRORS` | Get errors from a crawl job | Tool to retrieve errors from a Firecrawl crawl job. Use when you need to understand why certain pages failed to scrape or which URLs were blocked by robots.txt during a crawl operation. |
| `FIRECRAWL_CRAWL_LIST_ACTIVE` | Get all active crawl jobs | Tool to retrieve all active crawl jobs for the authenticated team. Use when you need to see which crawl operations are currently running. |
| `FIRECRAWL_CRAWL_PARAMS_PREVIEW` | Preview crawl parameters | Preview crawl parameters before starting a crawl by generating optimal configuration from natural language instructions. Use this tool to understand what crawl settings will be applied based on your requirements before executing a full crawl operation. The endpoint intelligently interprets natural language prompts to configure crawl parameters like include/exclude paths, depth limits, and domain scope. |
| `FIRECRAWL_CRAWL_V2` | Start a web crawl (v2) [NEW] | [NEW v2 API] Initiates a Firecrawl v2 web crawl with enhanced features over v1: natural language prompts for automatic crawler configuration, crawlEntireDomain for sibling/parent page discovery, better depth control with maxDiscoveryDepth, subdomain support, and full webhook configuration. Polls until crawl is complete. |
| `FIRECRAWL_CREATE_INTERACT_SESSION` | Create interact session | Create a standalone Firecrawl browser session for later code execution. |
| `FIRECRAWL_CREATE_MONITOR` | Create monitor | Create a scheduled Firecrawl monitor for scrape, crawl or search targets. Checks run on the configured schedule and consume provider credits. Configure optional webhooks, email notifications, or Slack notifications to receive meaningful change alerts. |
| `FIRECRAWL_CREDIT_USAGE_GET` | Get team credit usage | Tool to get current team credit usage information. Use when you need to check remaining credits or billing period details. |
| `FIRECRAWL_CREDIT_USAGE_GET_HISTORICAL` | Get historical team credit usage | Tool to retrieve historical team credit usage on a monthly basis. Use when you need to analyze credit consumption patterns over time, optionally segmented by API key. |
| `FIRECRAWL_DATALEGION_COMPANIES_ENRICH_BASE` | Company enrichment (base) with datalegion | Use the base Data Legion product by default for company enrichment. Choose the premium action only when the caller explicitly requests premium enrichment. Name matching is global, so include a domain or social URL for ambiguous names. |
| `FIRECRAWL_DATALEGION_COMPANIES_ENRICH_PREMIUM` | Company enrichment (premium) with datalegion | Use only when the caller explicitly requests Data Legion premium company enrichment; otherwise use the base action. Name matching is global, so include a domain or social URL for ambiguous names. |
| `FIRECRAWL_DATALEGION_PEOPLE_ENRICH_BASE_NO_CONTACT` | Person enrichment (base-no-contact) with datalegion | Use the base Data Legion product by default for person enrichment when personal contact data is not wanted. Choose a with-contact action only when the caller explicitly requests contact data. |
| `FIRECRAWL_DATALEGION_PEOPLE_ENRICH_BASE_WITH_CONTACT` | Person enrichment (base-with-contact) with datalegion | Use the base Data Legion product when the caller explicitly requests personal contact data. Contact entitlement comes from the dedicated credential, never from field projection. |
| `FIRECRAWL_DATALEGION_PEOPLE_ENRICH_PREMIUM_NO_CONTACT` | Person enrichment (premium-no-contact) with datalegion | Use only when the caller explicitly requests premium Data Legion person enrichment without personal contact data. Otherwise use the base no-contact action. |
| `FIRECRAWL_DATALEGION_PEOPLE_ENRICH_PREMIUM_WITH_CONTACT` | Person enrichment (premium-with-contact) with datalegion | Use only when the caller explicitly requests both premium Data Legion person enrichment and personal contact data. Otherwise use a lower-tier or no-contact action. |
| `FIRECRAWL_DELETE_INTERACT_SESSION` | Delete interact session | Destroy a standalone Firecrawl Interact session and release its resources. |
| `FIRECRAWL_DELETE_MONITOR` | Delete monitor | Delete a Firecrawl monitor by its UUID. |
| `FIRECRAWL_EXECUTE_INTERACT_SESSION` | Execute interact session | Execute code in an existing standalone Firecrawl Interact session. |
| `FIRECRAWL_FIND_RELATED_PAPERS` | Find related papers | Find related papers by seed reference and natural-language intent. Expand similar papers, citing papers, or references and rank the results. Returns at most k papers with poolSize and truncated metadata; this endpoint does not expose cursor or offset pagination. |
| `FIRECRAWL_FISCAL_AI_COMPANY_LIST` | Company directory with fiscal-ai | Call to discover what is covered, or to resolve names to identifiers when you do not already have a ticker. Check the per-company dataset list before assuming a costlier capability will answer for it. |
| `FIRECRAWL_FISCAL_AI_COMPANY_PROFILE` | Company profile with fiscal-ai | Call first when starting from a ticker or stable company or security identifier. It returns every other identifier, peers, and secondary listings. Use company/list when starting from only a company name. |
| `FIRECRAWL_FISCAL_AI_COMPANY_SEGMENTS_AND_KPIS` | Segments and KPIs with fiscal-ai | Call for the numbers a business is actually run on - segment revenue, units, subscribers - which never reach the three statements. Coverage is narrower than for financials, and varies by company. |
| `FIRECRAWL_FISCAL_AI_COMPANY_SHARES_OUTSTANDING` | Shares outstanding with fiscal-ai | Call when a per-share figure has to be computed, or when a dual-class structure means the headline share count is misleading. Point-in-time, not a series. |
| `FIRECRAWL_FISCAL_AI_EVENTS_CALENDAR` | Earnings calendar with fiscal-ai | Call to answer who reports when. Omit every company identifier for the whole calendar, which is what makes this the one capability here that answers a question not about a specific company. Read `eventStatus` before relying on a date - an estimated one moves. |
| `FIRECRAWL_FISCAL_AI_EVENTS_IR_EVENTS` | IR event resources with fiscal-ai | Call to find what exists for a quarter before asking for any of it - the deck, the release, the report, the transcript. Rows sharing a fiscal year and quarter are one event, so group on that pair rather than on the date. |
| `FIRECRAWL_FISCAL_AI_EVENTS_TRANSCRIPT` | Earnings call transcript with fiscal-ai | Call for what was said on the call, attributed and timed. The speaker mapping is what makes it worth more than the raw text: management's prepared remarks and an analyst's question can be told apart, and the Q&A boundary is given rather than guessed. |
| `FIRECRAWL_FISCAL_AI_FILINGS_LIST` | Company filings with fiscal-ai | Call to find out what exists and when it was filed, and to get the document links. The filing bytes themselves are not retrievable through this provider - see its page for why - so treat `pdfUrl` as a handoff. |
| `FIRECRAWL_FISCAL_AI_FINANCIALS_ADJUSTED_METRICS` | Adjusted metrics with fiscal-ai | Call when comparing against analyst estimates or consensus, which are quoted on an adjusted basis rather than a GAAP one. Not a substitute for the statements: these are management's adjustments, and the exclusions are theirs. |
| `FIRECRAWL_FISCAL_AI_FINANCIALS_BALANCE_SHEET` | Balance sheet with fiscal-ai | Call when comparing companies, screening, or computing anything that has to mean the same thing across two filers. The mapping is visible: each standardized metric names the as-reported lines behind it, so a surprising figure can be traced rather than trusted. |
| `FIRECRAWL_FISCAL_AI_FINANCIALS_BALANCE_SHEET_AS_REPORTED` | Balance sheet, as reported with fiscal-ai | Call when fidelity to the filing matters more than comparability: the labels and groupings are the company's own, so two companies cannot be lined up against each other. Use the standardized view for that. Each value carries a link back to the filing page it came from. |
| `FIRECRAWL_FISCAL_AI_FINANCIALS_CASH_FLOW_STATEMENT` | Cash flow statement with fiscal-ai | Call when comparing companies, screening, or computing anything that has to mean the same thing across two filers. The mapping is visible: each standardized metric names the as-reported lines behind it, so a surprising figure can be traced rather than trusted. |
| `FIRECRAWL_FISCAL_AI_FINANCIALS_CASH_FLOW_STATEMENT_AS_REPORTED` | Cash flow statement, as reported with fiscal-ai | Call when fidelity to the filing matters more than comparability: the labels and groupings are the company's own, so two companies cannot be lined up against each other. Use the standardized view for that. Each value carries a link back to the filing page it came from. |
| `FIRECRAWL_FISCAL_AI_FINANCIALS_INCOME_STATEMENT` | Income statement with fiscal-ai | Call when comparing companies, screening, or computing anything that has to mean the same thing across two filers. The mapping is visible: each standardized metric names the as-reported lines behind it, so a surprising figure can be traced rather than trusted. |
| `FIRECRAWL_FISCAL_AI_FINANCIALS_INCOME_STATEMENT_AS_REPORTED` | Income statement, as reported with fiscal-ai | Call when fidelity to the filing matters more than comparability: the labels and groupings are the company's own, so two companies cannot be lined up against each other. Use the standardized view for that. Each value carries a link back to the filing page it came from. |
| `FIRECRAWL_FISCAL_AI_FUND_LETTERS_COMPANIES` | Companies in fund letters with fiscal-ai | Call to find which companies professional investors are actually writing about, and how heavily, before asking what they said. |
| `FIRECRAWL_FISCAL_AI_FUND_LETTERS_COMPANY` | Theses on a company with fiscal-ai | Call for the qualitative case on a company as professional investors put it, with the stance and conviction attached. The one capability here that answers what people think rather than what was reported. |
| `FIRECRAWL_FISCAL_AI_FUND_LETTERS_DETAIL` | Fund letter with fiscal-ai | Call for what one letter actually argued. The narrative sections are the investor's own words; the theses are the extraction, and each names what it was based on so a thin mention is not mistaken for a conviction. |
| `FIRECRAWL_FISCAL_AI_FUND_LETTERS_INVESTOR` | Investor profile with fiscal-ai | Call to understand how a firm invests before weighting what it says about a company. The profile is derived from its own letters rather than from marketing material. |
| `FIRECRAWL_FISCAL_AI_FUND_LETTERS_INVESTORS` | Fund letter investors with fiscal-ai | Call to find the investorId for a firm, or to pick firms by style or sector focus before reading any letters. Sorted by coverage, so the most-covered firms come first. |
| `FIRECRAWL_FISCAL_AI_FUND_LETTERS_LIST` | Fund letters with fiscal-ai | Call to see what was published in a quarter. Returns the letter index rather than the letters - take a letterId to fund-letters/detail for the content. |
| `FIRECRAWL_FISCAL_AI_METRICS_RATIOS_LIST` | Ratio definitions with fiscal-ai | Call to find a ratio id before requesting a series, and to check `hasDailyData` before asking for a daily one - not every ratio has it. |
| `FIRECRAWL_FISCAL_AI_METRICS_STANDARDIZED` | Standardized metrics with fiscal-ai | Call to find the standardized metric id for a concept before requesting statements, rather than guessing at a name. Free, and takes no company. |
| `FIRECRAWL_FISCAL_AI_METRICS_STANDARDIZED_BY_TEMPLATE` | Standardized metrics by template with fiscal-ai | Call rather than the full list when the template is already known - it is the only place the prose definition and the sub-component breakdown of each metric are published, which is what settles what a line actually includes. |
| `FIRECRAWL_FISCAL_AI_OWNERSHIP_HOLDERS_LIST` | Institution directory with fiscal-ai | List institutions and their holder IDs in a paginated directory. The directory takes no company identifier. |
| `FIRECRAWL_FISCAL_AI_OWNERSHIP_HOLDER_HOLDINGS` | Holdings by institution with fiscal-ai | Call to read ownership from the investor's end rather than the company's - what a fund holds and how it is weighted. The counterpart to institutional-holders, over the same 13F data. |
| `FIRECRAWL_FISCAL_AI_OWNERSHIP_INSIDER_HOLDERS` | Insider holders with fiscal-ai | Call for the current standing position of officers and directors, including holdings held through trusts and other vehicles. Use insider-transactions for what they have been doing rather than what they hold. |
| `FIRECRAWL_FISCAL_AI_OWNERSHIP_INSIDER_TRANSACTIONS` | Insider transactions with fiscal-ai | Call to see insider activity over time. Read `transactionType` before drawing conclusions: an option exercise or a tax withholding is not a market sale, and they sit in the same series. |
| `FIRECRAWL_FISCAL_AI_OWNERSHIP_INSTITUTIONAL_HOLDERS` | Institutional holders with fiscal-ai | Call to see who institutionally owns a company and who moved last quarter. 13F data lags: the report date is the quarter end, the filing date is up to 45 days later, and both are returned so the lag is visible. |
| `FIRECRAWL_FISCAL_AI_PRICES_DAILY` | Daily prices with fiscal-ai | Call for a daily close series. Prices are split-adjusted already, so no correction against prices/splits is needed; the series is per listing, so a cross-listed company answers in whichever listing the identifier denoted. |
| `FIRECRAWL_FISCAL_AI_PRICES_INTRADAY` | Intraday prices with fiscal-ai | Call when the question is about movement within a session - a reaction to an announcement, say. Rounded to two decimals, so it is not a tick feed for execution purposes. |
| `FIRECRAWL_FISCAL_AI_PRICES_SPLITS` | Stock splits with fiscal-ai | Call to explain a discontinuity, or to reconcile against a price series from elsewhere that is not split-adjusted. The series returned by prices/daily already is, so this is not needed to correct it. |
| `FIRECRAWL_FISCAL_AI_RATIOS_DAILY` | Daily ratio series with fiscal-ai | Call when the question is how a ratio moved between reporting dates rather than what it was at them. Each day is recomputed against that day's close and the then-current fundamentals, so it is a real series, not a step function. |
| `FIRECRAWL_FISCAL_AI_RATIOS_SERIES` | Ratios by period with fiscal-ai | Call for valuation, margin and leverage ratios already computed against the reported statements, rather than recomputing them from financials and risking a different denominator. |
| `FIRECRAWL_FULLENRICH_COMPANIES_LOOKUP` | Company lookup with fullenrich | Resolve one company from its domain, LinkedIn company URL, or LinkedIn company ID. Returns firmographics, technologies, social profiles, and locations. |
| `FIRECRAWL_FULLENRICH_COMPANIES_MATCH` | Company match with fullenrich | Use only for strict exact-match semantics with a LinkedIn company URL. For broader resolution from a domain, LinkedIn URL, or LinkedIn ID, prefer companies/lookup. |
| `FIRECRAWL_FULLENRICH_COMPANIES_SEARCH` | Company search with fullenrich | Find companies by industry, size, location, technologies, or founding year. Combine filters and page through the results. Use companies/lookup when you already have a domain or LinkedIn identifier. |
| `FIRECRAWL_FULLENRICH_CONTACTS_MOBILE` | Mobile number with fullenrich | Find a person's mobile phone number from a LinkedIn URL, or from their name and employer. Each call enriches one contact; concurrent enrichments can hit rate limits. |
| `FIRECRAWL_FULLENRICH_CONTACTS_PERSONAL_EMAIL` | Personal email with fullenrich | Find a person's personal email from a LinkedIn URL, or from their name and employer; Schedule A bars marketing to personal addresses. Each call enriches one contact, and concurrent enrichments can hit rate limits. |
| `FIRECRAWL_FULLENRICH_CONTACTS_REVERSE_EMAIL` | Reverse email lookup with fullenrich | Identify the person and company behind a work or personal email address and return a professional profile. Each call looks up one email; concurrent enrichments can hit rate limits. |
| `FIRECRAWL_FULLENRICH_CONTACTS_WORK_EMAIL` | Work email with fullenrich | Find a person's work email from a LinkedIn URL, or from their name and employer. Each call enriches one contact; concurrent enrichments can hit rate limits. |
| `FIRECRAWL_FULLENRICH_PEOPLE_LOOKUP` | Person lookup with fullenrich | Resolve a person from a LinkedIn URL or ID, or a full name combined with a company domain, LinkedIn URL, or ID. Returns a profile, not verified email addresses or phone numbers. |
| `FIRECRAWL_FULLENRICH_PEOPLE_MATCH` | Person match with fullenrich | Use only for strict exact-match semantics with a LinkedIn profile URL. For broader resolution from a LinkedIn URL or ID, or from a name plus company identifiers, prefer people/lookup. |
| `FIRECRAWL_GET_AGENT_SNAPSHOT` | Get agent snapshot | Get an output snapshot of a spark-2 agent job using a snapshot ID from an artifact.updated trace event. |
| `FIRECRAWL_GET_AGENT_STATUS` | Get agent job status | Tool to get the status and results of an agent job. Use when you need to check if an agent job has completed and retrieve the collected data. Agent jobs autonomously search, navigate, and extract data from the web. |
| `FIRECRAWL_GET_AGENT_TRACE` | Get agent execution trace | Get execution events and optional browser live views for a Spark 2 agent job. Use to inspect progress, tool calls, errors, and artifact snapshot identifiers. Traces are only available for jobs run on Spark 2. |
| `FIRECRAWL_GET_MONITOR` | Get monitor | Get a Firecrawl monitor's configuration, schedule, and latest check summary. |
| `FIRECRAWL_GET_MONITOR_CHECK` | Get monitor check | Retrieve one Firecrawl monitor check and its detailed page results. |
| `FIRECRAWL_GET_RESEARCH_PAPER` | Get research paper | Inspect a research paper's metadata or read passages matching a question. Omit query to inspect metadata; supply query to read full-text passages. |
| `FIRECRAWL_GET_RESEARCH_PROTEIN` | Get research protein | Look up a UniProt protein by accession, entry name, gene, or exact name. |
| `FIRECRAWL_GET_SCRAPE_STATUS` | Get scrape job status | Get an existing Firecrawl scrape job's result by job ID, including requested content formats and metadata. |
| `FIRECRAWL_GET_THE_STATUS_OF_A_CRAWL_JOB` | Get the status of a crawl job | Retrieves the current status, progress, and details of a web crawl job, using the job ID obtained when the crawl was initiated. |
| `FIRECRAWL_GET_THREAT_PROTECTION_POLICY` | Get threat protection policy | Get the team's effective threat protection policy, including domain rules and request override settings. Threat protection is an enterprise feature and must be enabled for the team; otherwise Firecrawl returns HTTP 403. |
| `FIRECRAWL_INTERACT_WITH_SCRAPE` | Interact with scrape | Execute code or an AI prompt in the browser state associated with an existing scrape job. |
| `FIRECRAWL_LIST_AGENT_RUNS` | List agent runs | List one page of up to 20 Firecrawl agent runs, most recent first. Use before from the returned next URL to manually request another page. |
| `FIRECRAWL_LIST_BROWSER_PROFILES` | List browser profiles | List browser profiles saved for reuse by the team's browser sessions. |
| `FIRECRAWL_LIST_INTERACT_SESSIONS` | List interact sessions | List standalone Firecrawl Interact browser sessions, optionally by status. |
| `FIRECRAWL_LIST_MONITORS` | List monitors | List Firecrawl monitors with their schedules, targets and latest check summary. Use limit and offset to retrieve additional pages of monitors. |
| `FIRECRAWL_LIST_MONITOR_CHECKS` | List monitor checks | List recent check runs for a Firecrawl monitor. |
| `FIRECRAWL_LIST_PARSE_FORMATS` | List parse formats | List file formats supported by /parse, including extensions, MIME types and availability. |
| `FIRECRAWL_LIST_TEAM_ACTIVITY` | List team activity | List one page of the team's API activity from the last 24 hours. Optionally filter by endpoint. When has_more is true, pass the returned cursor to this action to manually fetch the next page. Job IDs can be used with the corresponding GET endpoint to retrieve full results. |
| `FIRECRAWL_MAP_MULTIPLE_URLS_BASED_ON_OPTIONS` | Map multiple URLs | Maps a website by discovering URLs from a starting base URL, with options to customize the crawl via search query, subdomain inclusion, sitemap handling, and result limits; search effectiveness is site-dependent. |
| `FIRECRAWL_ORIANE_INSTAGRAM_POSTS_SEARCH` | Search Instagram posts and reels with oriane | Search Oriane's indexed Instagram posts, captions and engagement. Platform is fixed to Instagram. Coverage and freshness depend on the existing index; this is not a complete live feed. Results include profileUrl; an empty result does not trigger ingestion. Choose projection: basic 20 credits, default 30 credits, full 40 credits per nonempty call. Search limit is at most 100; URL lookup targets one record. Empty results cost zero. |
| `FIRECRAWL_ORIANE_INSTAGRAM_POST_LOOKUP` | Look up Instagram post or reel with oriane | Resolve a canonical Instagram post/video URL against Oriane's index. Instagram uses the post shortcode; TikTok uses the numeric video ID. Empty results do not trigger ingestion. Choose projection: basic 20 credits, default 30 credits, full 40 credits per nonempty call. Search limit is at most 100; URL lookup targets one record. Empty results cost zero. |
| `FIRECRAWL_ORIANE_INSTAGRAM_PROFILES_SEARCH` | Search Instagram profiles with oriane | Search Oriane's indexed Instagram profiles, bios and follower counts. Platform is fixed to Instagram. Coverage and freshness depend on the existing index; this is not a complete live feed. Results include profileUrl; an empty result does not trigger ingestion. Choose projection: basic 20 credits, default 30 credits, full 40 credits per nonempty call. Search limit is at most 100; URL lookup targets one record. Empty results cost zero. |
| `FIRECRAWL_ORIANE_INSTAGRAM_PROFILE_LOOKUP` | Look up Instagram profile with oriane | Pass a canonical Instagram profile URL to look up account details in Oriane's index. Returns profileUrl with each match. Short links and post URLs are unsupported; empty results do not trigger ingestion. Choose projection: basic 20 credits, default 30 credits, full 40 credits per nonempty call. Search limit is at most 100; URL lookup targets one record. Empty results cost zero. |
| `FIRECRAWL_ORIANE_TIKTOK_POSTS_SEARCH` | Search TikTok videos with oriane | Search Oriane's indexed TikTok posts, captions and engagement. Platform is fixed to TikTok. Coverage and freshness depend on the existing index; this is not a complete live feed. Results include profileUrl; an empty result does not trigger ingestion. Choose projection: basic 20 credits, default 30 credits, full 40 credits per nonempty call. Search limit is at most 100; URL lookup targets one record. Empty results cost zero. |
| `FIRECRAWL_ORIANE_TIKTOK_PROFILES_SEARCH` | Search TikTok profiles with oriane | Search Oriane's indexed TikTok profiles, bios and follower counts. Platform is fixed to TikTok. Coverage and freshness depend on the existing index; this is not a complete live feed. Results include profileUrl; an empty result does not trigger ingestion. Choose projection: basic 20 credits, default 30 credits, full 40 credits per nonempty call. Search limit is at most 100; URL lookup targets one record. Empty results cost zero. |
| `FIRECRAWL_ORIANE_TIKTOK_PROFILE_LOOKUP` | Look up TikTok profile with oriane | Pass a canonical TikTok profile URL to look up account details in Oriane's index. Returns profileUrl with each match. Short links and post URLs are unsupported; empty results do not trigger ingestion. Choose projection: basic 20 credits, default 30 credits, full 40 credits per nonempty call. Search limit is at most 100; URL lookup targets one record. Empty results cost zero. |
| `FIRECRAWL_ORIANE_TIKTOK_VIDEO_LOOKUP` | Look up TikTok video with oriane | Resolve a canonical TikTok post/video URL against Oriane's index. Instagram uses the post shortcode; TikTok uses the numeric video ID. Empty results do not trigger ingestion. Choose projection: basic 20 credits, default 30 credits, full 40 credits per nonempty call. Search limit is at most 100; URL lookup targets one record. Empty results cost zero. |
| `FIRECRAWL_PARSE_FILE` | Parse file | Upload and parse a local file into markdown, HTML, links, images or JSON. Uses Firecrawl v2 /parse, without browser rendering or change tracking. Requires your own Firecrawl API connection and consumes provider credits. |
| `FIRECRAWL_PARTICLE_ADVERTISING_COMPANY` | Company profile with particle | Use for the company record behind a sponsor, an entity or a companies/search hit. For its podcast advertising footprint use advertising/company/overview; for firmographics or funding, a company data provider is the better source. |
| `FIRECRAWL_PARTICLE_ADVERTISING_COMPANY_OVERVIEW` | Company advertising profile with particle | Use for a company's podcast advertising footprint in one call, across all its brands. For the show list use advertising/company/shows. |
| `FIRECRAWL_PARTICLE_ADVERTISING_COMPANY_PLACEMENTS` | Company ad placements with particle | Use for the feed of a company's actual ad reads, episode by episode, to read or audit them. |
| `FIRECRAWL_PARTICLE_ADVERTISING_COMPANY_PROSPECTS` | Shows a company could advertise on with particle | Use as a buy-side prospect list: where an advertiser could go next, with the shows it already buys as the reason. |
| `FIRECRAWL_PARTICLE_ADVERTISING_COMPANY_SHOWS` | Shows carrying a company's ads with particle | Use for where a company advertises, ranked by volume, with the reads to sample. Pages are at most 24 rows. |
| `FIRECRAWL_PARTICLE_ADVERTISING_CO_OCCURRENCE` | Sponsors that appear together with particle | Use for who a sponsor shares ad breaks with: the advertisers that buy the same inventory. |
| `FIRECRAWL_PARTICLE_ADVERTISING_EPISODE` | Ads in an episode with particle | Use for exactly who advertised in one episode, with the offer and where in the episode the read sits. |
| `FIRECRAWL_PARTICLE_ADVERTISING_LEADERBOARD` | Sponsor leaderboard with particle | Use for the biggest podcast advertisers overall, in a period, or on one network. For the top-ten snapshot use advertising/leaderboard/preview. |
| `FIRECRAWL_PARTICLE_ADVERTISING_LEADERBOARD_PREVIEW` | Sponsor leaderboard, top ten with particle | Retrieve the top-ten podcast sponsor leaderboard for the trailing seven days, with ranking movement against a prior window. Rank by ad count, podcast reach, or episode reach. |
| `FIRECRAWL_PARTICLE_ADVERTISING_PUBLISHER` | Publisher advertising profile with particle | Use for how a network is monetised and who buys across it. For its shows ranked by ad volume use advertising/publisher/shows. |
| `FIRECRAWL_PARTICLE_ADVERTISING_PUBLISHERS_LEADERBOARD` | Publisher advertising leaderboard with particle | Use for which networks carry the most advertising, or monetise their catalogue most densely. |
| `FIRECRAWL_PARTICLE_ADVERTISING_PUBLISHER_SHOWS` | Shows of a publisher by ad volume with particle | Use for which of a network's shows carry the advertising. For the same catalogue by popularity use podcasts/publisher/shows. |
| `FIRECRAWL_PARTICLE_ADVERTISING_PUBLISHER_SPONSORS` | Sponsors of a publisher with particle | Use for who buys a network, and which of them buy it as a bundle: sort by podcast_coverage with a minimum. |
| `FIRECRAWL_PARTICLE_ADVERTISING_SHOW` | Show advertising profile with particle | Use for who sponsors a show and how heavily it is monetised. For the full per-sponsor list use advertising/show/sponsors. |
| `FIRECRAWL_PARTICLE_ADVERTISING_SHOW_PROSPECTS` | Sponsors a show could pitch with particle | Use as a prospecting list for a show selling its own inventory: who buys shows like mine and has not bought me. |
| `FIRECRAWL_PARTICLE_ADVERTISING_SHOW_SPONSORS` | Sponsors of a show with particle | Use for every advertiser on one show with counts and recency, or one company's brands on it. Set since and until on shows with extensive ad history to keep the query bounded. |
| `FIRECRAWL_PARTICLE_ADVERTISING_SPONSOR` | Sponsor profile with particle | Use to find who is buying advertising, or to go from a sponsor back to the company paying for it. For where it runs use advertising/sponsor/shows. |
| `FIRECRAWL_PARTICLE_ADVERTISING_SPONSORS` | Sponsor directory with particle | Use to find a sponsor by name or by company and pick up its id. For the biggest spenders use advertising/leaderboard. |
| `FIRECRAWL_PARTICLE_ADVERTISING_SPONSORS_TRENDING` | Trending sponsors with particle | Use for which advertisers are ramping podcast spend right now, by airdate. |
| `FIRECRAWL_PARTICLE_ADVERTISING_SPONSOR_PUBLISHERS` | Publishers a sponsor buys across with particle | Use to tell network buys from per-show buys: a sponsor at 60 to 100 percent coverage of several publishers is buying bundles. |
| `FIRECRAWL_PARTICLE_ADVERTISING_SPONSOR_SEGMENTS` | Ad reads of a sponsor with particle | Use to read the actual ad reads for a sponsor, then podcasts/segment/transcript for the words of one. |
| `FIRECRAWL_PARTICLE_ADVERTISING_SPONSOR_SHOWS` | Shows a sponsor buys with particle | Use for where an advertiser buys: the canonical footprint of one sponsor, or of a whole company across its brands. |
| `FIRECRAWL_PARTICLE_ADVERTISING_TIMESERIES` | Ad placements over time with particle | Use for how an advertiser's podcast spend trends by week or month, optionally on one show or network, and its host-read mix. |
| `FIRECRAWL_PARTICLE_BIAS_PUBLISHER` | Publisher bias profile with particle | Use for a network's political profile as a whole: how political its catalogue is and which way it leans. |
| `FIRECRAWL_PARTICLE_BIAS_PUBLISHERS_BY_BUCKET` | Publishers with shows in a bias bucket with particle | Use for which publishers carry the most shows of one lean: the flip of a publisher's own bias profile. |
| `FIRECRAWL_PARTICLE_BIAS_PUBLISHERS_LEADERBOARD` | Publisher bias leaderboard with particle | Use for which networks lean furthest left or right, are most political, or most ideologically diverse. |
| `FIRECRAWL_PARTICLE_BIAS_PUBLISHER_SHOWS` | Analysed shows of a publisher with particle | Use to list a network's shows by political lean, or only the ones in a bucket. |
| `FIRECRAWL_PARTICLE_BIAS_SHOW` | Show bias analysis with particle | Use for where a show sits politically and why, with the evidence to quote. The bucket alone rides on every show record as bias. |
| `FIRECRAWL_PARTICLE_CHARTS_CHART` | Entity chart edition with particle | Use for what podcasts are talking about most this week in one domain: the most-mentioned shows, films, games, teams or players, or the most-booked guests, with movement since last edition. |
| `FIRECRAWL_PARTICLE_CHARTS_LIST` | Entity charts with particle | Use to see which charts exist (all, tv-series, movies, video-games, nfl, nba, guests and so on) and who leads each, before fetching one with charts/chart. |
| `FIRECRAWL_PARTICLE_COMPANIES_COMPETITORS` | Company competitors with particle | Use for a company's competitive set with the reason each one is on it, before comparing their podcast presence or advertising. |
| `FIRECRAWL_PARTICLE_COMPANIES_EXTERNAL_LINKS` | Company profile links with particle | Use to get a company's handles, domain, CIK or ticker. The reverse, identifier to company, is entities/lookup. |
| `FIRECRAWL_PARTICLE_COMPANIES_PEOPLE` | People at a company with particle | Use to find executives and role holders at a company, or the marketing, brand and partnerships contacts a sponsorship conversation would go to. |
| `FIRECRAWL_PARTICLE_COMPANIES_PRODUCTS` | Company products with particle | Use to see what a company sells, structured by segment and product line, for example to match an ad read's offer to a product. |
| `FIRECRAWL_PARTICLE_COMPANIES_SEARCH` | Company directory with particle | Use to resolve a company by name, ticker, domain, CIK or Wikidata QID to the slug every company capability takes. The record itself is advertising/company. |
| `FIRECRAWL_PARTICLE_ENTITIES_GET` | Entity record with particle | Resolve one entity slug or ID to its knowledge-graph record and linked company or person. For where the entity was mentioned, use podcasts/mentions or podcasts/episodes/list with entity_id. |
| `FIRECRAWL_PARTICLE_ENTITIES_LIST` | Entity directory with particle | Use for the most-discussed entities overall, in one show, or of one kind, or to fetch several entities by slug at once. Takes no free text; for a name use entities/search. |
| `FIRECRAWL_PARTICLE_ENTITIES_LOOKUP` | Entity lookup by external identifier with particle | Use when you hold a LinkedIn slug, a handle, a domain, a ticker or a CIK and need the Particle person or company: the reverse of the external-links capabilities. |
| `FIRECRAWL_PARTICLE_ENTITIES_SEARCH` | Entity search with particle | Use to turn what someone typed into a specific person, company or entity and its slug, before asking what was said about it with podcasts/mentions or filtering episodes by it. Searching episodes directly is better when the topic, not a name, is the question. |
| `FIRECRAWL_PARTICLE_ENTITIES_TOPIC` | Topic profile with particle | Use to place a topic in the taxonomy and see its neighbours. For the shows in it use podcasts/list with topic_id; for episodes, podcasts/episodes/list. This returns classification, not passages. |
| `FIRECRAWL_PARTICLE_ENTITIES_TOPICS` | Topics with particle | Use to find the topic_id that podcasts/search, podcasts/list and the guest capabilities filter on. Walk down from the roots by passing parent_id. |
| `FIRECRAWL_PARTICLE_ENTITIES_TYPES` | Types with particle | Use to see what the type filter on entities/list can take. Skip it when listing without a filter. |
| `FIRECRAWL_PARTICLE_PEOPLE_EXTERNAL_LINKS` | Person profile links with particle | Use to get a person's LinkedIn or social handles. The reverse, handle to person, is entities/lookup. |
| `FIRECRAWL_PARTICLE_PEOPLE_GUEST` | Guest profile with particle | Use when the question is about someone as a podcast guest: how often they appear, where, and since when. For the episode list use people/guest/appearances. |
| `FIRECRAWL_PARTICLE_PEOPLE_GUESTS` | Guest directory with particle | Use to find guests by name, by show, by topic or by how often they appear, and pick up the person slug. For who is currently making the rounds use people/guests/trending. |
| `FIRECRAWL_PARTICLE_PEOPLE_GUESTS_TRENDING` | Trending guests with particle | Use for who is doing the podcast circuit right now: a book launch, a product unveil, a news moment, or someone new. For a steady-state directory use people/guests. |
| `FIRECRAWL_PARTICLE_PEOPLE_GUEST_APPEARANCES` | Guest appearances with particle | Use for where someone has appeared, episode by episode, to read what they said: take episode.id to podcasts/transcript with speaker set to their name. |
| `FIRECRAWL_PARTICLE_PEOPLE_GUEST_PITCH_LIST` | Shows a guest could appear on with particle | Use to build a pitch list for a guest: the shows most like the ones that already booked them, with the venues to cite. |
| `FIRECRAWL_PARTICLE_PEOPLE_GUEST_SHOWS` | Shows a guest has appeared on with particle | Use for the set of shows behind a guest rather than the episodes: which shows book them and how often. |
| `FIRECRAWL_PARTICLE_PEOPLE_PROFILE` | Person profile with particle | Retrieve a person's profile by person slug, knowledge-graph entity slug, or encoded person ID, including available work history and profile links. |
| `FIRECRAWL_PARTICLE_PEOPLE_SHOW_GUESTS` | Guest roster of a show with particle | Use for who has been on a show and how often. For who it could book next use people/show-recommended-guests. |
| `FIRECRAWL_PARTICLE_PEOPLE_SHOW_RECOMMENDED_GUESTS` | Guests a show could book with particle | Use as a booking pipeline for a show: guests its peers chose that it has not had yet. |
| `FIRECRAWL_PARTICLE_PODCASTS_CLIP` | Episode clip with particle | Use when a segment needs to be cited as a playable range rather than as text. For its words call podcasts/clip/transcript. |
| `FIRECRAWL_PARTICLE_PODCASTS_CLIPS` | Clip directory with particle | Use to browse quotable moments by show, speaker or kind. For clips about a subject, search episodes: matching clips ride inside each search result. |
| `FIRECRAWL_PARTICLE_PODCASTS_CLIP_TRANSCRIPT` | Clip transcript with particle | Use to quote a clip verbatim with speaker labels, or export it as subtitles with format srt. |
| `FIRECRAWL_PARTICLE_PODCASTS_EPISODE` | Podcast episode with particle | Use episode.id from a search match to get the full record and, when available, its web URL or direct audio stream. Neither link is guaranteed. For what was said, fetch podcasts/transcript. |
| `FIRECRAWL_PARTICLE_PODCASTS_EPISODES_FEED` | Episode feed with particle | Use to poll for new episodes of a set of shows or topics as they are transcribed: a resumable, strictly ordered pull. A filter is required. For a one-off list by date use podcasts/episodes/list. |
| `FIRECRAWL_PARTICLE_PODCASTS_EPISODES_LIST` | Episode directory with particle | Use for episode-level filtering without dialogue: every episode a person spoke on, every episode featuring a company, a show's episodes in a date range, episodes in a language. When the question is about what was said, search episodes instead. |
| `FIRECRAWL_PARTICLE_PODCASTS_EPISODES_LOOKUP` | Episode lookup by platform id with particle | Use when you hold a Spotify, Apple Podcasts or YouTube episode link, a platform episode id, or an RSS guid and need the Particle episode id to read its transcript. A transcript_status of transcribed means the transcript can be read now; requestable means it has not been transcribed yet. Guids match exactly as supplied. |
| `FIRECRAWL_PARTICLE_PODCASTS_EPISODES_SEARCH` | Episode search with particle | Use to find episodes that discussed something. This is the entry point: it returns ids the other podcast capabilities take. For every line about one person or company use podcasts/mentions instead. |
| `FIRECRAWL_PARTICLE_PODCASTS_EPISODES_TIMESERIES` | Episode counts over time with particle | Use for a trend rather than a list: how often a person appeared by month, how a show's output changed, how many episodes discussed a term each week. One call replaces paging the episode list per period. |
| `FIRECRAWL_PARTICLE_PODCASTS_EPISODE_CLIPS` | Episode clips with particle | Use for the quotable moments of an episode as bounded, playable ranges with a kind and a speaker. |
| `FIRECRAWL_PARTICLE_PODCASTS_EPISODE_ENTITIES` | Entities in an episode with particle | Use for what an episode was about in named things: the companies, people and products it discussed, ranked by salience. For where each one came up in the dialogue use podcasts/transcript/mentions. |
| `FIRECRAWL_PARTICLE_PODCASTS_EPISODE_RELATED` | Related episodes with particle | Use for who else covered this: the same story or subject on other shows, optionally within a week of the episode. |
| `FIRECRAWL_PARTICLE_PODCASTS_EPISODE_SEGMENTS` | Episode segments with particle | Use to see the structure of an episode and pick the section to read: which time ranges are ads to skip, where the interview starts, what each discussion covers. Then podcasts/segment/transcript for the words. |
| `FIRECRAWL_PARTICLE_PODCASTS_EPISODE_SPEAKERS` | Episode speakers with particle | Use to find who was on an episode and in what role, with the person slug to follow into people/profile or people/guest. Ask for the advertiser role to see who voiced the sponsor reads. |
| `FIRECRAWL_PARTICLE_PODCASTS_EPISODE_TOPICS` | Episode topics with particle | Use to classify an episode by subject area, or to pick up a topic_id for filtering shows and episodes. |
| `FIRECRAWL_PARTICLE_PODCASTS_LIST` | Show directory with particle | Use to browse shows by attribute rather than by name: a topic, a language, a brand-suitability tier, a length band, a cadence, an ad-free or interview format. For a name, podcasts/search is the canonical search. |
| `FIRECRAWL_PARTICLE_PODCASTS_LOOKUP` | Show lookup by platform id with particle | Use when you already hold an Apple collection id, Spotify show id, YouTube channel id or RSS feed URL and need the Particle podcast deterministically. For a name, use podcasts/search. |
| `FIRECRAWL_PARTICLE_PODCASTS_MENTIONS` | Dialogue mentions of an entity with particle | Find podcast dialogue mentions of a person or company, optionally filtered by show, publisher, episode, role, language, or date. Results are paginated by episode and mention windows may be truncated. |
| `FIRECRAWL_PARTICLE_PODCASTS_MENTIONS_TIMESERIES` | Mention counts over time with particle | Use for how mentions of a person or company trend by day, week or month, optionally within one show or network. One call instead of paging podcasts/mentions per period. |
| `FIRECRAWL_PARTICLE_PODCASTS_PUBLISHER` | Publisher profile with particle | Use to go from a show's publisher reference to the network record. For the network's shows call podcasts/publisher/shows; for its advertising, bias or suitability roll-ups use the capabilities under those concepts. |
| `FIRECRAWL_PARTICLE_PODCASTS_PUBLISHERS` | Publisher directory with particle | Use to find a network's slug by name before asking about its shows, advertising, bias or suitability. |
| `FIRECRAWL_PARTICLE_PODCASTS_PUBLISHER_SHOWS` | Shows of a publisher with particle | Use to walk a network's catalogue by audience. For the same catalogue ranked by ad volume use advertising/publisher/shows. |
| `FIRECRAWL_PARTICLE_PODCASTS_SEARCH` | Show search with particle | Use to turn a show name into its slug and record. To find what was said inside one, search episodes instead: this matches show metadata, not transcripts. For an Apple, Spotify or YouTube id use podcasts/lookup. |
| `FIRECRAWL_PARTICLE_PODCASTS_SEGMENT` | Episode segment with particle | Use to see what a matched segment is (an interview, a topic discussion, an ad) and its time range. For its text call podcasts/segment/transcript. |
| `FIRECRAWL_PARTICLE_PODCASTS_SEGMENTS` | Segment directory with particle | Use to pull one kind of section across a show: every interview, every ad read, every topic discussion in a date range. For one episode's structure use podcasts/episode/segments. |
| `FIRECRAWL_PARTICLE_PODCASTS_SEGMENT_TRANSCRIPT` | Segment transcript with particle | Use to read the words of one segment in full and in order, at the price of a segment rather than an episode. |
| `FIRECRAWL_PARTICLE_PODCASTS_SHOW` | Show profile with particle | Use when a search or an episode record gave you a podcast id and the full show record is needed, including the publisher to go up to and the slug every other show capability takes. |
| `FIRECRAWL_PARTICLE_PODCASTS_SHOW_EPISODES` | Episodes of a show with particle | Use to get from a show to its episodes and their ids: the latest episode, an episode by title, or the run of episodes in a date range. A podcast slug is never an episode id; this is how you get one. |
| `FIRECRAWL_PARTICLE_PODCASTS_SHOW_EXTERNAL_LINKS` | Show platform links with particle | Use to get a show's Apple, Spotify or YouTube ids and links, its social handles, or its website. The reverse direction, platform id to show, is podcasts/lookup. |
| `FIRECRAWL_PARTICLE_PODCASTS_SHOW_FORMAT` | Show format profile with particle | Use for the exact rates and distributions behind a show's format: how often it has guests, how long episodes run, how often it publishes and on which days. The compact form rides on every show record as format. |
| `FIRECRAWL_PARTICLE_PODCASTS_SHOW_MENTIONS` | Entity mentions in a show with particle | Use for how much one show talks about a person or company: an episode-level roll-up inside one podcast. For the dialogue lines themselves, across shows, use podcasts/mentions. |
| `FIRECRAWL_PARTICLE_PODCASTS_SHOW_RATINGS` | Show ratings with particle | Use to read what listeners wrote about a show. For the averages and histogram use podcasts/show/ratings-summary. |
| `FIRECRAWL_PARTICLE_PODCASTS_SHOW_RATINGS_SUMMARY` | Show ratings summary with particle | Use for a show's average rating and count per storefront, plus the combined figure and what recent reviews say in aggregate. |
| `FIRECRAWL_PARTICLE_PODCASTS_SHOW_RELATED` | Related shows with particle | Use for shows like this one: competitive sets, a listener's next show, or the peer set a sponsor or guest pitch cites. Branch on band rather than on the raw score. |
| `FIRECRAWL_PARTICLE_PODCASTS_TOPICS` | Top-level topics by show count with particle | Use to see which subject areas have the most shows. For the full taxonomy tree use entities/topics; for the shows in one topic use podcasts/list with topic_id. |
| `FIRECRAWL_PARTICLE_PODCASTS_TRANSCRIPT` | Episode transcript with particle | Use to read a whole episode rather than the excerpt a search returned. For one passage, podcasts/segment/transcript is smaller and cheaper; for a moment, podcasts/transcript/preview. |
| `FIRECRAWL_PARTICLE_PODCASTS_TRANSCRIPT_MENTIONS` | Entity mentions in a transcript with particle | Use to see exactly where and how a company, person or product was discussed within one episode, with the dialogue around each mention. Across episodes, use podcasts/mentions. |
| `FIRECRAWL_PARTICLE_PODCASTS_TRANSCRIPT_PREVIEW` | Transcript excerpt at a moment with particle | Use to read what was being said at a timestamp, or the opening of an episode, at a fifth of the full transcript's price. For a whole episode use podcasts/transcript. |
| `FIRECRAWL_PARTICLE_RANKINGS_CATEGORIES` | Ranking categories with particle | Use to find the category_slug the chart capabilities take. |
| `FIRECRAWL_PARTICLE_RANKINGS_CHARTS` | Chart entries with particle | Use for today's chart: the US Apple overall top podcasts with no arguments, or a country and category. Use rankings/categories and rankings/countries for the valid slugs. |
| `FIRECRAWL_PARTICLE_RANKINGS_COUNTRIES` | Ranking countries with particle | Use to find the country codes the chart capabilities take. |
| `FIRECRAWL_PARTICLE_RANKINGS_HISTORY` | Chart slot history with particle | Use for how a chart looked on past days, or how one show moved within it. For one show across every chart use rankings/show/history. |
| `FIRECRAWL_PARTICLE_RANKINGS_MOVERS` | Chart movers with particle | Use for what debuted, climbed, fell or dropped off a chart since yesterday or over a window. |
| `FIRECRAWL_PARTICLE_RANKINGS_SHOW` | Current rankings of a show with particle | Use for where a show charts today, everywhere it charts. For a one-number summary use rankings/show/summary. |
| `FIRECRAWL_PARTICLE_RANKINGS_SHOW_HISTORY` | Ranking history of a show with particle | Use for a show's chart trajectory over time. |
| `FIRECRAWL_PARTICLE_RANKINGS_SHOW_SUMMARY` | Chart presence summary with particle | Use for how big a show is on the charts in one call: its best rank and how widely it charts. |
| `FIRECRAWL_PARTICLE_RANKINGS_SOURCES` | Ranking sources with particle | Use to check which chart sources exist and how fresh the snapshot is. |
| `FIRECRAWL_PARTICLE_SUITABILITY_CATEGORY_PUBLISHERS` | Publishers by exposure to a category with particle | Use to pivot on one category for a regulated or family brand: which networks carry the most, or least, alcohol, weapons, adult or hate-speech exposure. |
| `FIRECRAWL_PARTICLE_SUITABILITY_GUEST` | Guest suitability exposure with particle | Use for what kind of shows a guest tends to appear on, in brand-safety terms. |
| `FIRECRAWL_PARTICLE_SUITABILITY_PUBLISHER` | Publisher suitability profile with particle | Use for how brand-safe a network's catalogue is as a whole and where its exposure sits. |
| `FIRECRAWL_PARTICLE_SUITABILITY_PUBLISHERS_LEADERBOARD` | Publisher suitability leaderboard with particle | Use for the safest or riskiest networks to buy, or the most broadly placeable. |
| `FIRECRAWL_PARTICLE_SUITABILITY_PUBLISHER_SHOWS` | Assessed shows of a publisher with particle | Use to build an inclusion or exclusion list inside one network: its shows by tier, or the ones exposed in a category. |
| `FIRECRAWL_PARTICLE_SUITABILITY_SHOW` | Show suitability assessment with particle | Use for whether a show is safe to advertise on and in which categories it is exposed, with the evidence. The tier alone rides on every show record as suitability_tier. |
| `FIRECRAWL_PEOPLE_DATA_LABS_COMPANY_ENRICH` | Company enrichment with people-data-labs | Use when you have one company and want its firmographics, funding and headcount. Give it a domain, ticker or social profile if you possibly can - a bare name is the identifier most likely to miss. |
| `FIRECRAWL_PEOPLE_DATA_LABS_COMPANY_SEARCH` | Company search with people-data-labs | Search companies by attributes such as industry, headcount, funding stage, and location using a query or SQL. Each returned company costs 50 credits; pages contain at most two companies. |
| `FIRECRAWL_QUEUE_GET` | Get team queue status | Tool to retrieve metrics about the team's scrape queue. Use when you need to check queue status, job counts, or concurrency limits. |
| `FIRECRAWL_RUN_MONITOR` | Run monitor | Run a Firecrawl monitor immediately by queuing a manual check. Checks consume provider credits. Returns the queued check, not completed results; list monitor checks to follow progress. Returns HTTP 409 when a check is already running. |
| `FIRECRAWL_SCRAPE` | Scrape URL | Scrapes a publicly accessible URL in specified formats, optionally using browser actions or structured JSON extraction. Managed Firecrawl connections support only basic formats without browser actions or extraction add-ons. |
| `FIRECRAWL_SEARCH` | Search | Searches the web for a query, optionally scraping result content in specified formats. Managed Firecrawl connections support only basic content formats. |
| `FIRECRAWL_SEARCH_DEVELOPER_INDEX` | Search developer index | Search documentation, issues, pull requests, and READMEs in Firecrawl's developer index, with matched passages and index coverage. |
| `FIRECRAWL_SEARCH_GOVERNMENT_INDEX` | Search government index | Search US federal, state, and local statutes, regulations, codes, court opinions, and government publications. Optional filters combine with AND and only match labeled pages; no hits does not establish that no applicable law exists. Results may be historical or third-party reproductions: verify issuer, jurisdiction, enacted/effective status, and version before citing governing law. |
| `FIRECRAWL_SEARCH_PEOPLE_APOLLO` | Search people with Apollo | Search professional profile previews by role, company, keywords and location through Firecrawl Alexandria Apollo. Returns first names, masked surnames, titles, organizations and contact-availability flags, not revealed email addresses. Request one page at a time with page and per_page (maximum 100). |
| `FIRECRAWL_SEARCH_PEOPLE_FULLENRICH` | Search people with FullEnrich | Search professional profiles by current or past roles, employers, skills, education and location through Firecrawl Alexandria FullEnrich. Returns one page with provider pagination metadata. Use offset up to 10,000, then metadata.search_after with unchanged filters. Up to 6 records per page; default 2. Contact email and phone enrichment is separate. A team administrator must accept FullEnrich terms in Firecrawl before use. |
| `FIRECRAWL_SEARCH_RESEARCH_PAPERS` | Search research papers | Search research papers by natural-language query, with optional author, category, and date filters. Returns up to k ranked papers; no cursor pagination is supported. |
| `FIRECRAWL_SIMILARWEB_CHANNELS_SHARE` | Marketing channel shares with similarweb | Use for marketing channel shares for one complete month. Subscription availability applies. The Similarweb-only monthly credit allowance applies. |
| `FIRECRAWL_SIMILARWEB_CHANNELS_TRAFFIC` | Marketing channel traffic with similarweb | Use for marketing channel traffic for one complete month. Subscription availability applies. The Similarweb-only monthly credit allowance applies. |
| `FIRECRAWL_SIMILARWEB_WEB_GEOGRAPHY` | Traffic geography with similarweb | Use for traffic geography for one complete month. Subscription availability applies. The Similarweb-only monthly credit allowance applies. |
| `FIRECRAWL_SIMILARWEB_WEB_INCOMING_REFERRALS` | Incoming referral domains with similarweb | List domains sending referral traffic to the supplied domain for one complete month, using record-offset pagination. Use web/referrals when page-number pagination is preferable. |
| `FIRECRAWL_SIMILARWEB_WEB_PPC_SPEND` | Paid search spend with similarweb | Use for paid search spend for one complete month. Subscription availability applies. The Similarweb-only monthly credit allowance applies. |
| `FIRECRAWL_SIMILARWEB_WEB_REFERRALS` | Referral traffic with similarweb | List domains sending referral traffic to the supplied domain for one complete month, using page-number pagination. Use web/incoming-referrals when record-offset pagination is preferable. |
| `FIRECRAWL_SIMILARWEB_WEB_TRAFFIC` | Traffic and engagement with similarweb | Use for traffic and engagement for one complete month. Subscription availability applies. The Similarweb-only monthly credit allowance applies. |
| `FIRECRAWL_SIMILARWEB_WEB_WEBSITE_REFERRALS_OUTGOING_REFERRALS` | Outgoing referrals with similarweb | List domains that receive referral traffic from the supplied domain, optionally filtered by date, country, device, and granularity. Use incoming-referrals to find domains sending traffic to the supplied domain. |
| `FIRECRAWL_START_AGENT` | Start an agent job | Tool to start an agent job for agentic web extraction with multi-page navigation and interaction capabilities. Use when you need to autonomously gather data from the web with complex navigation requirements. The agent can search, navigate, and extract information across multiple pages based on your natural language prompt. |
| `FIRECRAWL_STOP_SCRAPE_INTERACTION` | Stop scrape interaction | Stop a scrape job's interactive browser session, releasing browser resources and finalizing duration-based billing. |
| `FIRECRAWL_SUBMIT_JOB_FEEDBACK` | Submit job feedback | Submit feedback for a Firecrawl v2 search, scrape, parse, map, or jobs job. For search, scrape, parse, and map, include at least one substantive signal: issues, note, valuableSources, valuableResults (search), missingContent, querySuggestions, url, or pageNumbers. For jobs, rating is sufficient; objective and externalRequestId are also available. Availability and credit refunds depend on the provider's team policy and daily cap. |
| `FIRECRAWL_SUBMIT_SEARCH_FEEDBACK` | Submit search feedback | Submit feedback for a Firecrawl search job returned by /search. For good feedback include valuableSources or valuableResults; for partial include either of those or missingContent; for bad include missingContent or querySuggestions. Availability and credit refunds depend on the provider's team policy and daily cap. |
| `FIRECRAWL_TOKEN_USAGE_GET` | Get team token usage | Tool to retrieve the current team's token usage and balance information for Firecrawl's Extract feature. Use when you need to check remaining token credits, plan allocation, or billing period details. |
| `FIRECRAWL_TOKEN_USAGE_GET_HISTORICAL` | Get historical team token usage | Tool to retrieve historical team token usage on a monthly basis. Use when you need to analyze token consumption patterns over time, optionally segmented by API key. |
| `FIRECRAWL_UPDATE_MONITOR` | Update monitor | Update a Firecrawl monitor's settings, targets, schedule or active status. Supply at least one update field; omitted fields remain unchanged. Resuming an active schedule causes future checks to consume provider credits. |
| `FIRECRAWL_UPDATE_THREAT_PROTECTION_POLICY` | Update threat protection policy | Replace the team's threat protection policy (enterprise feature, team admins only). This is a full-document update: unspecified fields reset to provider defaults. Read the current policy first if existing settings should be retained. Normal mode checks URLs against Google Web Risk (+2 credits per URL scanned). |
| `FIRECRAWL_UPSPRING_ADS_BREAKDOWN` | Creative breakdown with upspring | Use for how a market advertises: the share of hooks, personas, offers or formats across a vertical, brand or filter. Run it twice, once with min_impressions=4, to see what the winning ads over-index on. |
| `FIRECRAWL_UPSPRING_ADS_BROWSE` | Browse ads with upspring | Use to list a brand's or a vertical's ads by filter: what an advertiser is running now (advertiser_id + is_active=true), or the winners in a category (order_by=best, min_impressions=4). |
| `FIRECRAWL_UPSPRING_ADS_DETAIL` | Ad detail with upspring | Use for everything about one ad: the hook, offer, landing page and whether the page delivers what the ad promises. Add include=full for scenes, transcript, overlays and narrative. |
| `FIRECRAWL_UPSPRING_ADS_SEARCH` | Search ads with upspring | Use to find Meta ads matching a free-text idea, relevance-ranked across Upspring's competitor ad corpus. Re-rank the page by strength.impressions, then open the finalists with ads/detail. For the newest or best-performing ads without a query use ads/browse. |
| `FIRECRAWL_UPSPRING_ADS_SIMILAR` | Similar ads with upspring | Use to find ads creatively like one ad, from the same brand and from its competitors. |
| `FIRECRAWL_UPSPRING_ADVERTISERS_BRIEF` | Advertiser brief with upspring | Use for a brand's ad strategy at a glance: size grades, Facebook and Instagram followers, Reddit sentiment, its creative fingerprint (personas, mechanisms, hooks, media mix, funnel), hook themes and its top ads. |
| `FIRECRAWL_UPSPRING_ADVERTISERS_BY_DOMAIN` | Advertiser by domain with upspring | Use when all you have is a company's website: resolves it to one advertiser and returns the same brief as advertisers/brief. Never 404s; a domain Upspring cannot source answers status unavailable and is not charged. |
| `FIRECRAWL_UPSPRING_ADVERTISERS_COMPARE` | Compare advertisers with upspring | Use to put two brands' ad strategies side by side: where they overlap, where they differ, and what each leaves open. |
| `FIRECRAWL_UPSPRING_ADVERTISERS_PEERS` | Peer advertisers with upspring | Use for brands like this one: same category, vertical, geography or size band. For creative similarity instead use advertisers/similar. |
| `FIRECRAWL_UPSPRING_ADVERTISERS_REQUEST` | Request an advertiser with upspring | Use when advertisers/brief answers not found or status unavailable for an advertiser id you know exists: asks Upspring to source it, then poll advertisers/brief. Idempotent; each new advertiser counts against a daily limit. |
| `FIRECRAWL_UPSPRING_ADVERTISERS_SEARCH` | Find advertisers with upspring | Use to find a brand's advertiser id by name, website or Facebook page, or to list the advertisers in a vertical, category or size tier. For one brand from its domain with the full brief in one call use advertisers/by-domain. |
| `FIRECRAWL_UPSPRING_ADVERTISERS_SIMILAR` | Similar advertisers with upspring | Use for a brand's closest competitors: advertisers going after the same audience with comparable creative strategies. |
| `FIRECRAWL_UPSPRING_TAXONOMY_VERTICAL` | Vertical vocabulary with upspring | Use, free, before filtering ads by persona, hook or another dimension: lists the valid ids in one vertical. |
| `FIRECRAWL_UPSPRING_TAXONOMY_VERTICALS` | Verticals and categories with upspring | Use first, free, to learn the vertical and category ids the ads and advertiser filters accept. |

## Supported Triggers

None listed.

## Installation and MCP Setup

### Path 1: SDK Installation

#### Path 1, Step 1: Install Composio

Install the Composio SDK, the OpenAI provider, and the OpenAI SDK
```python
pip install composio composio_openai openai
```

```typescript
npm install @composio/core @composio/openai openai
```

#### Path 1, Step 2: Create a Composio session

Initialize Composio with the OpenAI Responses provider and create a session scoped to Firecrawl
```python
import json
from openai import OpenAI
from composio import Composio
from composio_openai import OpenAIResponsesProvider

composio = Composio(provider=OpenAIResponsesProvider())
client = OpenAI()

session = composio.create(user_id="your-user-id", toolkits=["firecrawl"])
tools = session.tools()
```

```typescript
import OpenAI from "openai";
import { Composio } from "@composio/core";
import { OpenAIResponsesProvider } from "@composio/openai";

const composio = new Composio({ provider: new OpenAIResponsesProvider() });
const client = new OpenAI();

const session = await composio.create("your-user-id", { toolkits: ["firecrawl"] });
const tools = await session.tools();
```

#### Path 1, Step 3: Run Firecrawl tools with your agent

Send a request, execute the Firecrawl tool calls through the session, and print the final answer
```python
response = client.responses.create(
    model="gpt-5.6-sol",
    tools=tools,
    input=[{"role": "user", "content": "Crawl https://docs.python.org and extract all tutorial links."}],
)

while True:
    tool_calls = [o for o in response.output if o.type == "function_call"]
    if not tool_calls:
        break
    results = composio.provider.handle_tool_calls(response=response, session=session)
    response = client.responses.create(
        model="gpt-5.6-sol",
        tools=tools,
        previous_response_id=response.id,
        input=[
            {"type": "function_call_output", "call_id": call.call_id, "output": json.dumps(results[i])}
            for i, call in enumerate(tool_calls)
        ],
    )

print(response.output_text)
```

```typescript
let response = await client.responses.create({
  model: "gpt-5.6-sol",
  tools,
  input: [{ role: "user", content: "Crawl https://docs.python.org and extract all tutorial links." }],
});

while (response.output.some((o) => o.type === "function_call")) {
  const outputs = await composio.provider.handleToolCalls(session, response.output);
  response = await client.responses.create({
    model: "gpt-5.6-sol",
    tools,
    previous_response_id: response.id,
    input: outputs,
  });
}

console.log(response.output_text);
```

### Path 2: MCP Server Setup

#### Path 2, Step 1: Install Composio

Install the Composio SDK and your agent framework
```python
pip install composio claude-agent-sdk
```

```typescript
npm install @composio/core ai @ai-sdk/mcp @ai-sdk/openai
```

#### Path 2, Step 2: Create a session with MCP enabled

Create a session scoped to Firecrawl and read its MCP URL and headers
```python
from composio import Composio

composio = Composio()
session = composio.create(user_id="your-user-id", toolkits=["firecrawl"], mcp=True)
```

```typescript
import { Composio } from "@composio/core";

const composio = new Composio();
const { mcp } = await composio.create("your-user-id", {
  toolkits: ["firecrawl"],
  mcp: true,
});
```

#### Path 2, Step 3: Connect your agent to the MCP server

Pass the session's MCP URL and headers to your agent and run a Firecrawl request
```python
import asyncio
from claude_agent_sdk import ClaudeSDKClient, ClaudeAgentOptions, AssistantMessage, TextBlock

options = ClaudeAgentOptions(
    mcp_servers={
        "composio": {
            "type": "http",
            "url": session.mcp.url,
            "headers": session.mcp.headers,
        }
    },
    system_prompt="You are a helpful assistant with access to Firecrawl tools.",
    tools=[],
    allowed_tools=["mcp__composio__*"],
)

async def main():
    async with ClaudeSDKClient(options=options) as client:
        await client.query("Crawl https://docs.python.org and extract all tutorial links.")
        async for message in client.receive_response():
            if isinstance(message, AssistantMessage):
                for block in message.content:
                    if isinstance(block, TextBlock):
                        print(block.text)

asyncio.run(main())
```

```typescript
import { createMCPClient } from "@ai-sdk/mcp";
import { openai } from "@ai-sdk/openai";
import { generateText, stepCountIs } from "ai";

const client = await createMCPClient({
  transport: { type: "http", url: mcp.url, headers: mcp.headers },
});

const { text } = await generateText({
  model: openai("gpt-5.6-sol"),
  tools: await client.tools(),
  prompt: "Crawl https://docs.python.org and extract all tutorial links.",
  stopWhen: stepCountIs(10),
});

console.log(text);
await client.close();
```

## What you can do with Firecrawl and AI agents

### Get told when a page changes

For always-on agents (OpenClaw, Hermes). Scrapes a page every morning, compares it with yesterday's copy and messages you only when it changes.

Cost on Composio Instant: Less than $0.01 per run

```text
Every morning at 8, scrape [URL, like a competitor's pricing page or a changelog] and compare it with the copy you saved yesterday. Message me only when the content changes, and show what was added and what was removed.
```

### Apply a migration guide to your code

For code editors (Cursor, VS Code). Reads a library's migration guide from the web and updates the affected code in your project.

Cost on Composio Instant: Less than $0.01

```text
Scrape the migration guide at [URL] and read it in full. Then go through this project, list every place that uses an API the guide changes, and update the code to the new version step by step.
```

### Turn a web page into clean text

For chat apps (Claude, ChatGPT). Grabs the main content of a public page as clean markdown, without the menus and footers, and sums it up.

Cost on Composio Instant: Less than $0.01

```text
Scrape [URL] and give me the main content as clean markdown, then a 5-bullet summary of the key points.
```

## Why Use Composio?

### 1. AI Native Firecrawl Integration

- Supports both Firecrawl MCP and direct API based integrations
- Structured, LLM-friendly schemas for reliable tool execution
- Rich coverage for crawling, extracting, and indexing web data

### 2. Managed Auth

- Built-in API key management with secure storage
- Central place to manage, scope, and revoke Firecrawl access
- Per user and per environment credentials instead of hard-coded keys

### 3. Agent Optimized Design

- Tools are tuned using real error and success rates to improve reliability over time
- Comprehensive execution logs so you always know what ran, when, and on whose behalf

### 4. Enterprise Grade Security

- Fine-grained RBAC so you control which agents and users can access Firecrawl
- Scoped, least privilege access to Firecrawl resources
- Full audit trail of agent actions to support review and compliance

## Use Firecrawl with any AI Agent Framework

Choose a framework you want to connect Firecrawl with:

- [Claude Code](https://composio.dev/toolkits/firecrawl/framework/claude-code)
- [Cursor](https://composio.dev/toolkits/firecrawl/framework/cursor)
- [ChatGPT](https://composio.dev/toolkits/firecrawl/framework/chatgpt)
- [Claude Cowork](https://composio.dev/toolkits/firecrawl/framework/claude-cowork)
- [Antigravity](https://composio.dev/toolkits/firecrawl/framework/antigravity)
- [OpenAI Agents SDK](https://composio.dev/toolkits/firecrawl/framework/open-ai-agents-sdk)
- [Claude Agent SDK](https://composio.dev/toolkits/firecrawl/framework/claude-agents-sdk)
- [Grok Bot](https://composio.dev/toolkits/firecrawl/framework/grok-bot)
- [Muse](https://composio.dev/toolkits/firecrawl/framework/muse)
- [Codex](https://composio.dev/toolkits/firecrawl/framework/codex)
- [Grok Build](https://composio.dev/toolkits/firecrawl/framework/grok-build)
- [VS Code](https://composio.dev/toolkits/firecrawl/framework/vscode)
- [OpenCode](https://composio.dev/toolkits/firecrawl/framework/opencode)
- [OpenClaw](https://composio.dev/toolkits/firecrawl/framework/openclaw)
- [Hermes](https://composio.dev/toolkits/firecrawl/framework/hermes-agent)
- [Pi](https://composio.dev/toolkits/firecrawl/framework/pi-agent)
- [DeepSeek Harness](https://composio.dev/toolkits/firecrawl/framework/deepseek)
- [Google ADK](https://composio.dev/toolkits/firecrawl/framework/google-adk)
- [LangChain](https://composio.dev/toolkits/firecrawl/framework/langchain)
- [Vercel AI SDK](https://composio.dev/toolkits/firecrawl/framework/ai-sdk)
- [Mastra AI](https://composio.dev/toolkits/firecrawl/framework/mastra-ai)
- [CrewAI](https://composio.dev/toolkits/firecrawl/framework/crew-ai)

## Related Toolkits

- [Tavily](https://composio.dev/toolkits/tavily) - Tavily offers powerful search and data retrieval from documents, databases, and the web. It helps teams locate and filter information instantly, saving hours on research.
- [Exa](https://composio.dev/toolkits/exa) - Exa is a data extraction and search platform for gathering and analyzing information from websites, APIs, or databases. It helps teams quickly surface insights and automate data-driven workflows.
- [Serpapi](https://composio.dev/toolkits/serpapi) - SerpApi is a real-time API for structured search engine results. It lets you automate SERP data collection, parsing, and analysis for SEO and research.
- [Excel](https://composio.dev/toolkits/excel) - Microsoft Excel is the spreadsheet app in Microsoft 365 for organizing, calculating and charting data. Finance, ops and sales teams use it to build models, track work and turn raw numbers into reports they can share.
- [Peopledatalabs](https://composio.dev/toolkits/peopledatalabs) - Peopledatalabs delivers B2B data enrichment and identity resolution APIs. Supercharge your apps with accurate, up-to-date business and contact data.
- [Snowflake](https://composio.dev/toolkits/snowflake) - Snowflake is a cloud data warehouse built for elastic scaling, secure data sharing, and fast SQL analytics across major clouds.
- [Posthog](https://composio.dev/toolkits/posthog) - PostHog is an open-source analytics platform for tracking user interactions and product metrics. It helps teams refine features, analyze funnels, and reduce churn with actionable insights.
- [21risk](https://composio.dev/toolkits/_21risk) - 21RISK is a web app built for easy checklist, audit, and compliance management. It streamlines risk processes so teams can focus on what matters.
- [0xArchive](https://composio.dev/toolkits/0xarchive) - 0xArchive is a crypto data service for historical and current market data, quality signals, feedback, and webhooks. It helps teams access reliable crypto data and manage REST integrations from one API.
- [0xArchive MCP](https://composio.dev/toolkits/0xarchive_mcp) - 0xArchive MCP is a crypto market data service for Hyperliquid, HIP-3, HIP-4, spot, and Lighter markets. It combines historical and live data with quality checks and webhook management.
- [21RISK MCP](https://composio.dev/toolkits/_21risk_mcp) - 21RISK MCP is a hosted MCP server for 21RISK checklists, audits, risks, and actions. It provides a simple, secure way to access 21RISK tools and documentation.
- [A7s MCP](https://composio.dev/toolkits/a7s_mcp) - A7s MCP is a hosted server for web traffic, AI reader, revenue, Search Console, and Cloudflare data. It brings SEO and AI visibility workflows into one agent-ready interface.
- [Abstract](https://composio.dev/toolkits/abstract) - Abstract provides a suite of APIs for automating data validation and enrichment tasks. It helps developers streamline workflows and ensure data quality with minimal effort.
- [AccuWeather](https://composio.dev/toolkits/accu_weather) - AccuWeather is a global weather service providing current conditions, forecasts, MinuteCast precipitation, alerts, and lightning data. Use it for fast, localized forecasts and real-time weather alerts.
- [Adafruit IO](https://composio.dev/toolkits/adafruit_io) - Adafruit IO is Adafruit's cloud platform for connected device and IoT project data. It helps you store, visualize, and act on sensor feeds without running your own backend.
- [Addressfinder](https://composio.dev/toolkits/addressfinder) - Addressfinder is a data quality platform for verifying addresses, emails, and phone numbers. It helps you ensure accurate customer and contact data every time.
- [Aevia Modeler MCP](https://composio.dev/toolkits/aeviamodeler_mcp) - Aevia Modeler MCP is a hosted sustainability modeling service for life cycle assessment data and research. It helps teams build product systems and evaluate environmental impacts with structured tools.
- [Agentql](https://composio.dev/toolkits/agentql) - Agentql is a toolkit that connects AI agents to the web using a specialized query language. It enables structured web interaction and data extraction for smarter automations.
- [Agenty](https://composio.dev/toolkits/agenty) - Agenty is a web scraping and automation platform for extracting data and automating browser tasks—no coding needed. It streamlines data collection, monitoring, and repetitive online actions.
- [Agenty MCP](https://composio.dev/toolkits/agenty_mcp) - Agenty is a web scraping and automation platform for extracting data from websites. Its MCP server gives AI agents direct access to scraping, crawling, and data automation tools.

## Frequently Asked Questions

### Do I need my own developer credentials to use Firecrawl with Composio?

Not for everything. On Composio Instant, FIRECRAWL_SEARCH, FIRECRAWL_SCRAPE, FIRECRAWL_MAP_MULTIPLE_URLS_BASED_ON_OPTIONS, FIRECRAWL_SEARCH_PEOPLE_APOLLO and FIRECRAWL_SEARCH_PEOPLE_FULLENRICH run without your own Firecrawl key. Crawl, batch scrape and Agent need your own Firecrawl API key. Once it is set up, Composio handles secure credential storage and API request handling for you.

### Can I use multiple toolkits together?

Yes! Composio's Tool Router enables agents to use multiple toolkits. [Learn more](https://docs.composio.dev/tool-router/overview).

### Is Composio secure?

Composio is SOC 2 and ISO 27001 compliant with all data encrypted in transit and at rest. [Learn more](https://trust.composio.dev).

### What if the API changes?

Composio maintains and updates all toolkit integrations automatically, so your agents always work with the latest API versions.

### What is Firecrawl Alexandria?

Firecrawl Alexandria is an API aggregator that gives AI agents hundreds of data providers through one Firecrawl API key. The Apollo, FullEnrich and other data provider tools in this toolkit come from it. Learn more at [Firecrawl Alexandria](https://alexandria.firecrawl.dev).

---
[See all toolkits](https://composio.dev/toolkits) · [Composio docs](https://docs.composio.dev/llms.txt)
