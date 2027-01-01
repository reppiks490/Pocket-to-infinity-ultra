# Public provider sources
- DeepWiki: https://docs.devin.ai/work-with-devin/deepwiki-mcp
- AWS anonymous knowledge: https://docs.aws.amazon.com/agent-toolkit/latest/userguide/mcp-server.html
- Microsoft Release Communications: https://learn.microsoft.com/en-us/microsoft-365/admin/manage/mrc-mcp
- Cloudflare Agents docs: https://developers.cloudflare.com/agents/model-context-protocol/cloudflare/servers-for-cloudflare/
- Hugging Face public MCP: https://huggingface.co/mcp (exact anonymous MCP discovery and successful public Hub metadata calls; private account actions not exposed)
- MCP Registry: https://github.com/modelcontextprotocol/registry/blob/main/docs/modelcontextprotocol-io/registry-aggregators.mdx
- PyPI: https://docs.pypi.org/api/json/ and https://docs.pypi.org/api/index-api/
- npm registry: https://github.com/npm/registry/blob/main/docs/REGISTRY-API.md
- Crossref: https://www.crossref.org/documentation/retrieve-metadata/rest-api/
- World Bank: https://datahelpdesk.worldbank.org/knowledgebase/articles/889392-about-the-indicators-api
- Treasury FiscalData: https://fiscaldata.treasury.gov/datasets/debt-to-the-penny/ and https://fiscaldata.treasury.gov/datasets/average-interest-rates-treasury-securities/average-interest-rates

### Wave 10: public research data
- GBIF API reference: https://techdocs.gbif.org/en/openapi/ (taxonomy lookup, matching, search, children, synonyms, vernacular names, public dataset metadata; no detailed occurrence locations or write API).
- Europe PMC REST: https://europepmc.org/RestfulWebService ; official training https://www.ebi.ac.uk/training/online/courses/embl-ebi-programmatically/europe-pmc-programmatically/ (bibliographic search, citations and references; metadata only).
- USGS Earthquake Catalog: https://earthquake.usgs.gov/fdsnws/event/1/ (bounded query, count, event record; research not emergency alerts).

### Wave 11 source-backed public metadata
RubyGems API: https://guides.rubygems.org/rubygems-org-api/ ; deps.dev v3: https://docs.deps.dev/api/v3/ ; Debian Sources API: https://sources.debian.org/doc/api/ ; GitLab public project and repository API: https://docs.gitlab.com/api/projects/ , https://docs.gitlab.com/api/repositories/ , https://docs.gitlab.com/api/branches/ , https://docs.gitlab.com/api/tags/ , https://docs.gitlab.com/api/commits/ ; NASA Image and Video Library metadata API: https://images.nasa.gov/docs/images.nasa.gov_api_docs.pdf ; World Bank aggregate metadata API: https://datahelpdesk.worldbank.org/knowledgebase/articles/898614-aggregate-api-queries ; Library of Congress bibliographic API: https://www.loc.gov/apis/json-and-yaml/requests/endpoints/ . No media downloads, no private data, no source code execution, no access keys or writes. Distinct routes only; refused, timed-out or redirect samples not active.

## P20 release wave (2026-12-28, v0.12.0)
Base Site v14 SHA 2bcf7e689acb37c8b4c5cc07abfd4b8862cdcab1. 260 distinct registered routes: 133 bundled/local, 13 legacy public HTTPS, 33 direct public MCP, 81 public REST. The 80 additions are 55 bounded local computations and 25 public data operations. No catalog entry is an authorization grant. All local input is caller-supplied; no file scanning, arbitrary code, credentials or live trades. P05 recommendation is a deterministic planning operation (not a new counted route); P06 transport hardening and P07 host negotiation are separate portable improvements. P07 requires operator-reviewed live declarations and authorized receiving-host callbacks, not entitlement transfer.

### New public provider documentation
- ClinicalTrials.gov API v2: https://clinicaltrials.gov/data-about-studies/learn-about-api ; https://clinicaltrials.gov/api/oas/v2/ctg-oas-v2.yaml
- National Weather Service API: https://www.weather.gov/documentation/services-web-api
- FDA enforcement and metadata: https://open.fda.gov/apis/food/enforcement/ ; https://open.fda.gov/apis/drug/enforcement/ ; https://open.fda.gov/apis/device/510k/how-to-use-the-endpoint/ ; https://open.fda.gov/apis/drug/label/
- NCBI E-utilities: https://www.ncbi.nlm.nih.gov/books/NBK25499/
- Siemens public MCP documentation: https://mcp.siemens.com/docs ; fixed public endpoint https://mcp.siemens.com/mcp
- NASA Earthdata MCP: https://nasa.github.io/earthdata-mcp/consumers/earthdata-mcp-server-user-guide/ ; fixed public endpoint https://cmr.earthdata.nasa.gov/mcp/v1

Public APIs are bounded, fixed-origin, read-only and no key. NCBI/FDA pacing is per runtime process, not a distributed/global quota guarantee. ClinicalTrials search returns only the bounded first page, not token-driven pagination. FDA historical metadata is not a recall alert or medical recommendation; NWS is not for urgent weather decisions. MCP schemas and read-only tool policy are pinned; missing readOnlyHint only allowed where specifically reviewed for public discovery. Public responses are untrusted data and not executed. Provider output changes, availability and size limits remain. Source citation and license routes evaluate supplied metadata/policy, not authenticated timestamps or legal advice.

P01 large-response handling and P13+ later security/ledger/UI candidates were not merged in this wave. Existing 2 MB large-response limit remains, including the observed PyPI NumPy limitation. Detailed route semantics and examples are in the source registry and test files.

### P02 second public API candidate (base v15)
Twelve new bounded, fixed-origin GET-only routes across NOAA CO-OPS, Federal Register and DataCite. No credential, subscription, document-body retrieval or provider writes. Each admitted route was exercised against the original provider through isolated built Worker and portable Python; not yet published at this source candidate. Public data and operational availability remain provider-dependent. Tide predictions are forecasts, not measurements; datum and units are metric MLLW for water-level samples. Federal Register metadata is informational, not legal authority. DataCite only exposes Findable public metadata.

## P20 v16 incremental release
PyPI projects and version metadata use a bounded streaming projection of reviewed /info fields; size, deadline, and retained-byte limits remain and no automatic retries are added. Public metadata is not package installation or code execution. Added local research, developer, graph, numerical/statistical and structured-data routes are deterministic supplied-input computations, not authenticity or market validation; workflow checkpoints replay only built-in local routes and refuse failed prefixes.

## P20 v17 incremental candidate
PyPI Simple Index uses the bounded validated streaming projection for name/versions/meta, preserving existing project/version streaming and provider pacing. Siemens maps are public place metadata and distance/time estimates, not turn-by-turn navigation, private geolocation, or live traffic proof. Public REST routes use reviewed exact provider endpoints; deterministic local computation does not authenticate data. Ingress and evidence receipt checks fail closed on malformed inputs.

## Public PubMed wrapper (P03 wave 4 candidate)
The third-party cyanheads PubMed MCP project documents its public hosted endpoint at https://github.com/cyanheads/pubmed-mcp-server (https://pubmed.caseyjhand.com/mcp). This is not an NCBI-operated MCP service; the project documents ESpell, MeSH and PMC ID Converter as upstream NCBI data sources. Pocket allows only reviewed no-key public metadata tools: spelling suggestion, bounded vocabulary record lookup (details forced off), and exact article identifier conversion. No medical advice, personal/health record inputs, full text, paid calls or automatic query execution. Unresolved ID records retain only their submitted ID/status and never elevate input echoes into mappings. The fixed provider endpoint, exact advertised input and output schema, read-only hint and projected structured response all must match. Availability/rate limits vary; no bypass or retry. RefScout public endpoint returned HTTP 403 and was not bound.

## P20 v18 incremental release candidate
FDA drug-label metadata uses bounded incremental parsing of a reviewed field projection, not medical advice or full label retrieval. Three public PubMed MCP metadata helpers and eight additional reviewed REST routes retain fixed origins and no paid or private dispatch. Nonstream provider parsing rejects malformed/duplicate/deep/nonfinite JSON; negotiated MCP sessions and pagination remain bounded. Evidence capture uses the same strict frame gate as default stdio, bounded file identity checks and pinned heads; no authenticity promises. Local typed preflight and bounded search/index caches preserve explicit owner execution and deterministic fixture counts.

## Atlas mission public reads
NOAA SWPC GOES six-hour X-ray observations (source order, not current reading): https://www.swpc.noaa.gov/products/goes-x-ray-flux and https://services.swpc.noaa.gov/json/goes/primary/ . US Naval Observatory primary lunar phase predictions, UT: https://aa.usno.navy.mil/data/api . NOAA Aviation Weather Center public airport metadata only, single ICAO per request, 60-second pacing: https://aviationweather.gov/data/api/ . No aircraft tracking or navigation guidance.

## Public API wave 5
United Nations Statistics Division SDG Goal metadata (no achievement claim): https://unstats.un.org/SDGAPI/swagger/ . EMBL-EBI QuickGO public ontology identity and category metadata only (no sequences or experimental protocols): https://www.ebi.ac.uk/QuickGO/api/index.html and https://www.ebi.ac.uk/QuickGO/api/example.html . No redirect following, anonymous fixed HTTPS GET and source-order bounded projections.

## Galaxy 0.18.0 and Star Atlas v2

The user supplied Star Atlas revision b3c2ab1378b1bce0d454302a5f9e2a41dece668b. Its library and Studio use Pocket’s current catalog and on-device runtime. See star-atlas/README.md and the accompanying asset licenses for source credits. The web edition keeps HTTP lookups on the original public services. Examples and recent successful results are labeled separately.

The 12 additional local methods are original JavaScript and Python implementations. They require no additional model or package. They cover a Hampel filter (zero median absolute deviation flags every deviation from the local median), a scalar random walk Kalman filter, phase folding, trailing RMS, absolute-distance dynamic time warping, exact penalized segmentation, Croston’s intermittent demand estimator, least-squares isotonic regression, the empirical distribution and population Gini coefficient, a minimization Pareto frontier, and gaps in ordered integer IDs. Their inputs are in execution-bridge/discovery.json. Small reference cases and input-refusal checks are in scripts/check-discovery.py. These demonstrations do not establish accuracy for an individual forecast.
## Public API wave 6
NOAA NCEI Access Data Service: https://www.ncei.noaa.gov/access/search/documentation/data-service/ ; single station/date daily climate, global hourly and global summary of day. Daily climate metric values, hourly quality-coded compound and daily synoptic source units preserved; missing sentinel and quality flags are not parsed or converted into observations. UK Environment Agency flood-monitoring public station/measure metadata and date-bounded readings: https://environment.data.gov.uk/flood-monitoring/doc/reference ; source timestamps, mASD for stage, UK Open Government Licence (https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). Not emergency guidance or current state assertions. Anonymous fixed-origin GET only.

## Public API wave 7
WoRMS Editorial Board, World Register of Marine Species: https://www.marinespecies.org/rest/ ; https://www.marinespecies.org/aphia.php?p=webservice ; exact taxonomic name/ID, synonyms, bounded children. Taxon status and modification time retained, no occurrence coordinates. Zenodo public repository metadata: https://developers.zenodo.org/ ; version and concept DOI, resource type, license identifier and publication/creation/update times, no abstracts or file requests. Anonymous fixed HTTPS GET; no authentication, redirects or protected data downloads. Harvard Dataverse redirects and unobserved WoRMS vernacular endpoint not bound.

### P02 wave 8 public fiscal metadata
- US Treasury open API: https://fiscaldata.treasury.gov/api-documentation/ ; daily cash balance source https://fiscaldata.treasury.gov/datasets/daily-treasury-statement/ ; quarterly reporting rates https://fiscaldata.treasury.gov/datasets/treasury-reporting-rates-exchange/ . Preserve source dates, raw numeric and null strings, account labels; no current market FX quote or real-time cash claim. Two NASA EONET indexes and an event route were excluded after non-JSON responses in at least one runtime; no retries.

### P02 wave 9: public service discovery and calendar
- GOV.UK Search API https://docs.publishing.service.gov.uk/repos/search-api/using-the-search-api.html ; Content API https://content-api.publishing.service.gov.uk/reference.html ; holidays catalogue https://www.api.gov.uk/gds/bank-holidays/ ; reuse terms and rate limits https://www.gov.uk/help/reuse-govuk-content . Metadata source and paths retained, not legal advice; no user data, content body or document downloads.
- NOAA NWS API https://www.weather.gov/documentation/services-web-api ; forecast zone paths controlled, source narrative retained as published, not active safety alerts or current conditions.

### P02 wave11 vehicle metadata
- NHTSA public vPIC API https://vpic.nhtsa.dot.gov/api/ and rate-control/fee FAQ https://vpic.nhtsa.dot.gov/api/home/index/faq ; public recall APIs https://www.nhtsa.gov/nhtsa-datasets-and-apis . No VIN, individual owner data or download. Source campaign received date retained verbatim (no date format inference), bounded metadata sample not current repair status, safety certification, or exhaustive recall check.
