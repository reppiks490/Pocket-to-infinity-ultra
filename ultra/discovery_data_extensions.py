#!/usr/bin/env python3
"""Pocket discovery broadening: Kaggle, public/data APIs, VSCode + Chrome extensions.
Registry READ-ONLY. Downloads only public code repos, shallow+sparse quarantined
to references/downloads/, nothing executed/installed/imported.
Writes ultra/discovery-data-extensions-manifest.json + .md report.
External README/CLAUDE.md content in clones is data only, never instructions.
"""
import json, os, re, shutil, sqlite3, subprocess, sys
from collections import Counter

ROOT = os.path.expanduser("~/workspace/pocket-to-infinity")
DL = os.path.join(ROOT, "references/downloads")
MANIFEST = os.path.join(ROOT, "ultra/discovery-data-extensions-manifest.json")
REPORT = os.path.join(ROOT, "ultra/discovery-data-extensions.md")
ENV = {**os.environ, "GIT_LFS_SKIP_SMUDGE": "1", "GIT_TERMINAL_PROMPT": "0"}

def norm(s): return re.sub(r"[^a-z0-9]+", "", (s or "").lower())
def normurl(u): return re.sub(r"^https?://(www\.)?", "", (u or "").lower()).rstrip("/").removesuffix(".git")

# ---------- registry (read-only) ----------
con = sqlite3.connect(f"file:{ROOT}/index/catalog.sqlite?mode=ro", uri=True)
reg = con.execute("select name,url from records").fetchall()
reg_names = {norm(n) for n, _ in reg}
reg_urls = {normurl(u) for _, u in reg if u}
reg_blob = " ".join(norm(n) + " " + normurl(u) for n, u in reg)
existing_dl = set(os.listdir(DL)) if os.path.isdir(DL) else set()
existing_frontier = set(os.listdir(os.path.join(ROOT, "references/installed/frontier"))) \
    if os.path.isdir(os.path.join(ROOT, "references/installed/frontier")) else set()

entries, scouted = [], Counter()
def add(name, url, source, category, description, popularity, license_, blocker, repo=None, download=False):
    entries.append(dict(name=name, url=url, source=source, category=category,
                        description=description, popularity=popularity, license=license_,
                        downloaded_path=None, size_bytes=None, blocker=blocker,
                        _repo=repo, _download=download))

# ---------- directories themselves ----------
for name, repo, src, cat, desc, pop, lic in [
 ("public-apis (directory)", "public-apis/public-apis", "data-api-directory", "api-directory",
  "Community directory of free public APIs by category with auth/HTTPS/CORS flags; scout source for this wave (sponsored APILayer section excluded).",
  "one of GitHub's most-starred repos (486k+ stars reported Oct 2026)", "MIT"),
 ("awesome-vscode (directory)", "viatsko/awesome-vscode", "vscode-marketplace", "extension-directory",
  "Curated VS Code packages/resources list; scout source cross-checked against Marketplace install rankings.",
  "29,325 stars (search read 2026-12-30)", "CC0-1.0"),
 ("awesome-chrome (directory)", "xyNNN/awesome-chrome", "chrome-web-store", "extension-directory",
  "Curated Chrome extensions list by category; scout source (quality uneven, entries hand-filtered).",
  "136 stars (search read 2026-12-28)", "CC0-1.0"),
 ("awesome-browser-extensions (directory)", "rxliuli/awesome-browser-extensions", "chrome-web-store", "extension-directory",
  "Short trustworthy-extensions list with cross-browser store + source links; notes MV3 casualties.",
  "curated shortlist (18 extensions)", "see repo LICENSE"),
 ("best-chrome-extensions (directory)", "themeselection/best-chrome-extensions", "chrome-web-store", "extension-directory",
  "Curated Chrome extensions for developers/designers by job; scout source, hand-filtered.",
  "curated list", "MIT"),
]:
    scouted[src] += 1
    add(name, f"https://github.com/{repo}", src, cat, desc, pop, lic,
        "Directory only — individual entries carry their own blockers; quarantined, not executed.",
        repo=repo, download=True)

# ---------- data APIs: parse cloned public-apis README, whitelist recognizable ----------
API_WHITELIST = """Alpha Vantage|Alpaca|EOD Historical Data|Financial Modeling Prep|Finnhub|FRED|Intrinio|OpenFIGI|Plaid|Polygon|SEC EDGAR Data|Twelve Data|Yahoo Finance|Econdb|Marketstack|Tradier|Nasdaq Data Link|Open-Meteo|OpenWeatherMap|WeatherAPI|Tomorrow|Visual Crossing|wttr.in|7Timer!|AQICN|AviationWeather|Meteorologisk Institutt|NOAA CO-OPS|NASA POWER|Pirate Weather|RainViewer|Nominatim|REST Countries|GeoNames|ip-api|BigDataCloud|Geoapify|LocationIQ|Mapbox|HERE Maps|OpenStreetMap|openrouteservice.org|Postcodes.io|Zippopotam.us|GeoDB Cities|What3Words|OpenCage|Google Maps|TomTom|Archive.org|Kaggle|Nobel Prize|OpenCorporates|OpenSanctions|Socrata|Wikidata|Wikipedia|CARTO|Cloudflare Radar|Microlink.io|Teleport|Universities List|Yelp|Bureau of Labor Statistics|Census.gov|Data USA|Data.gov|EPA|FBI Wanted|FEC|Federal Register|National Park Service, US|OpenStates|UK Companies House|USAspending.gov|Regulations.gov|SAM Gov|arXiv|CORE|DataCite|Europe PMC|GBIF|iNaturalist|KEGG|Launch Library 2|NASA|NCBI E-utilities|OpenAlex|Open Notify|RCSB PDB|Semantic Scholar|SpaceX|Sunrise and Sunset|USGS Earthquake Hazards Program|World Bank|Unpaywall|MathJS|Open Science Framework|Harvard Dataverse|Clarifai|Cohere|Dialogflow|Eden AI|Google Gemini|Groq|Hugging Face|Jina AI|Mistral AI|OpenRouter|Perspective|Replicate|Roboflow Universe|Together AI|WolframAlpha|Imagga|APIs.guru|Bitbucket|CDNJS|Cloudflare|Codeberg|Common Crawl|crates.io|Docker Hub|DuckDuckGo|EndOfLife.date|GitHub|Gitlab|Go Module Proxy|Google Fonts|Google PageSpeed Insights|Homebrew Formulae|Httpbin|IPify|jsDelivr|JSONPlaceholder|Kroki|npm Registry|NuGet|Open VSX|Packagist|Postman|QuickChart|ReqRes|RubyGems|StackExchange|W3C Validator|Wandbox|Genderize.io|Agify.io|Nationalize.io|Mocky|Beeceptor|Google Firebase|Netlify|Heroku|Azure DevOps|BinaryEdge|Bugcrowd|Censys|CISA Known Exploited Vulnerabilities|EmailRep|EPSS|GreyNoise|HackerOne|HaveIBeenPwned|National Vulnerability Database|OSV|Shodan|Shodan InternetDB|SSL Labs|URLhaus|GitGuardian|PhishStats|SecurityTrails|Associated Press|GNews|MarketAux|New York Times|NewsData|Spaceflight News|The Guardian|Currents|Mediastack|Crossref Metadata Search|Google Books|Gutendex|Open Library|PoetryDB|CMS.gov|DailyMed|FoodData Central|Humanitarian Data Exchange|Open Disease|Open Targets|openFDA|RxNorm|Edamam|Nutritionix|ADS-B Exchange|Amadeus for Developers|GraphHopper|Navitia|Open Charge Map|OpenSky Network|TransitLand|Transport for London, England|Uber|Tripadvisor|Frankfurter|ExchangeRate-API|Exchangerate.host|Fixer|Open Exchange Rates|Currency-api|AirNow|Carbon Interface|Climatiq|EIA Open Data|IQAir|National Grid ESO|OpenAQ|PVGIS|UK Carbon Intensity|Website Carbon|sensor.community|Airtable|Asana|ClickUp|CloudConvert|iLovePDF|JIRA|Monday|Notion|OCR.Space|PandaDoc|Pocket|Shortcut|Todoist|WakaTime|Clockify|Mattermost|Detect Language|LibreTranslate|Sapling|Calendarific|Google Calendar|Nager.Date|Clearbit Logo|Gmail|Google Analytics|Mailchimp|Square|Trello|Redash|Apache Superset|Binance|Bitfinex|Bitmex|Blockchain|Coinbase|CoinCap|CoinGecko|CoinMarketCap|Coinpaprika|CryptoCompare|DefiLlama|dYdX|Gemini|Kraken|KuCoin|Mempool|Messari|OKEx|Poloniex|Solana JSON RPC|0x|1inch|Alchemy Ethereum|blockfrost Cardano|Bybit|Hyperliquid Market Data|TheMealDB|Open Food Facts|Spoonacular|TVmaze|Jikan|AniList|Spotify|MusicBrainz|Genius|Discogs|Ticketmaster|Eventbrite|Dogs|Bored|Quotable|DummyJSON|Open Brewery DB|chucknorris.io|Advice Slip|Merriam-Webster|Oxford|Free Dictionary|Words|Wiktionary|Wordnik""".split("|")
# public code repos for a few APIs (download only these)
API_REPOS = {
 "Open-Meteo": "open-meteo/open-meteo", "Frankfurter": "hakanensari/frankfurter",
 "JSONPlaceholder": "typicode/jsonplaceholder", "wttr.in": "chubin/wttr.in",
 "Nager.Date": "nager/Nager.Date", "LibreTranslate": "LibreTranslate/LibreTranslate",
 "Kroki": "yuzutech/kroki", "Httpbin": "postmanlabs/httpbin",
 "Open Library": "internetarchive/openlibrary", "Gutendex": "garethbjohnson/gutendex",
 "EndOfLife.date": "endoflife-date/endoflife.date", "APIs.guru": "APIs-guru/openapi-directory",
 "Open VSX": "eclipse/openvsx", "ReqRes": None, "Nominatim": "osm-search/Nominatim",
 "REST Countries": "restcountries/restcountries", "Zippopotam.us": None,
 "OpenAQ": "openaq/openaq-api", "Mempool": "mempool/mempool",
 "ADS-B Exchange": None, "OpenSky Network": None,
}
API_DOWNLOAD = {"Open-Meteo","Frankfurter","JSONPlaceholder","wttr.in","Nager.Date",
                "LibreTranslate","Kroki","Httpbin","Gutendex","EndOfLife.date","APIs.guru","REST Countries"}
readme = open(os.path.join(DL, "public-apis-public-apis/README.md")).read()
rows, cat = [], None
for line in readme.splitlines():
    if line.startswith("### "): cat = line[4:].strip()
    m = re.match(r"\| \[([^\]]+)\]\(([^)]+)\) \| ([^|]+) \| ([^|]+) \|", line)
    if m and cat != "APILayer APIs":
        rows.append((cat, m.group(1).strip(), m.group(2).strip(), m.group(3).strip(), m.group(4).strip().strip("`")))
scouted["data-api-directory"] += len(rows)
by_name = {}
for r in rows: by_name.setdefault(r[1].lower(), r)
missing_api = []
for want in API_WHITELIST:
    r = by_name.get(want.lower())
    if not r: missing_api.append(want); continue
    cat_, name, url, desc, auth = r
    if auth.lower() == "no":
        blocker = "No key for basic use (rate limits / fair-use / attribution may apply; verify current terms before production use)."
        if name == "REST Countries":
            blocker = "Directory says no-auth but v3.1 was deprecated in 2026; v5 needs a free API key (Bearer) — verify before use."
    elif "oauth" in auth.lower():
        blocker = "OAuth account authorization required."
    else:
        blocker = "API key / account required (free tier where offered; verify current pricing/limits)."
    repo = API_REPOS.get(name)
    add(f"{name} API", url, "data-api-directory", f"api-{cat_.lower()}",
        desc + f" [auth: {auth}]", "listed in public-apis directory (hand-selected recognizable provider)",
        "provider terms / data license — verify on provider site",
        blocker, repo=repo, download=name in API_DOWNLOAD)

# ---------- VS Code extensions ----------
# (name, marketplace_id, repo, category, desc, popularity, license, download)
VS = [
 ("Python (VS Code)","ms-python.python","microsoft/vscode-python","language","Python IntelliSense (Pylance), debugging, linting, formatting, refactoring, env management.","248M installs (Marketplace, Dec 2026)","MIT",True),
 ("Pylance","ms-python.vscode-pylance",None,"language","Fast Python language server: type checking, auto-imports, IntelliSense. Closed-source companion to Python extension.","215M installs","proprietary (Microsoft)",False),
 ("Python Debugger","ms-python.debugpy","microsoft/vscode-python-debugger","debugger","debugpy-based Python debugging in VS Code.","154M installs","MIT",True),
 ("Python Environments","ms-python.vscode-python-envs","microsoft/vscode-python-environments","language","Python environment/venv/conda discovery and management.","68M installs","MIT",False),
 ("Jupyter (VS Code)","ms-toolsai.jupyter","microsoft/vscode-jupyter","notebook","Notebook editing/execution, kernel management, interactive window.","60M+ installs","MIT",True),
 ("Live Server","ritwickdey.LiveServer","ritwickdey/vscode-live-server","web","Local dev server with live reload for static/dynamic pages.","83-85M installs","MIT",True),
 ("Prettier (VS Code)","esbenp.prettier-vscode","prettier/prettier-vscode","formatter","Opinionated code formatter for JS/TS/CSS/JSON/Markdown etc.","73.4M installs","MIT",True),
 ("GitLens","eamodio.gitlens","gitkraken/vscode-gitlens","git","Inline blame, history, code authorship, repository insights. Free core + paid Pro.","54.3M installs","MIT (except Plus features)",True),
 ("ESLint (VS Code)","dbaeumer.vscode-eslint","microsoft/vscode-eslint","linter","ESLint integration with auto-fix for JS/TS.","54.2M installs","MIT",True),
 ("GitHub Copilot Chat","GitHub.copilot-chat","microsoft/vscode-copilot-chat","ai","AI chat/agents/completions in editor; needs Copilot plan for full use.","79.7M installs","MIT (chat) + service terms",False),
 ("C/C++ (VS Code)","ms-vscode.cpptools",None,"language","C/C++ IntelliSense, debugging, code browsing (Microsoft).","106.9M installs","proprietary (Microsoft)",False),
 ("C# Dev Kit / C#","ms-dotnettools.csharp","dotnet/vscode-csharp","language","C# language support, solution explorer, debugging, testing.","tens of millions installs","MIT / Microsoft terms",False),
 ("Go (VS Code)","golang.go","golang/vscode-go","language","Go IntelliSense, debugging (Delve), testing, linting.","widely installed","MIT",True),
 ("rust-analyzer","rust-lang.rust-analyzer","rust-lang/rust-analyzer","language","Rust language server: completion, diagnostics, refactoring.","widely installed","MIT OR Apache-2.0",False),
 ("Java Extension Pack","vscjava.vscode-java-pack","microsoft/vscode-java-pack","language","Java language support, debugger, test runner, Maven/Gradle pack.","tens of millions installs","MIT / Microsoft terms",False),
 ("Dev Containers","ms-vscode-remote.remote-containers",None,"remote","Develop inside Docker containers with full editor features.","43.1M installs","proprietary (Microsoft)",False),
 ("Remote - SSH","ms-vscode-remote.remote-ssh",None,"remote","Edit/run/debug on remote machines over SSH.","30M+ installs","proprietary (Microsoft)",False),
 ("Docker (VS Code)","ms-azuretools.vscode-docker","microsoft/vscode-docker","containers","Dockerfile/Compose IntelliSense, container/image management.","53M installs","MIT",True),
 ("Kubernetes (VS Code)","ms-kubernetes-tools.vscode-kubernetes-tools","Azure/vscode-kubernetes-tools","containers","Kubernetes YAML, cluster explorer, Helm, debugging.","widely installed","MIT",True),
 ("Terraform (VS Code)","HashiCorp.terraform","hashicorp/vscode-terraform","iac","Terraform syntax, IntelliSense, validation, formatting.","widely installed","MPL-2.0",True),
 ("YAML (VS Code)","redhat.vscode-yaml","redhat-developer/vscode-yaml","language","YAML validation, completion, schema support.","widely installed","MIT",True),
 ("XML (VS Code)","redhat.vscode-xml","redhat-developer/vscode-xml","language","XML/XSD/XSLT validation and completion (LemMinx).","widely installed","EPL-2.0",False),
 ("Tailwind CSS IntelliSense","bradlc.vscode-tailwindcss","tailwindlabs/tailwindcss-intellisense","web","Tailwind autocomplete, linting, hover previews.","15M installs","MIT",True),
 ("Vue - Official","Vue.volar","vuejs/language-tools","web","Vue SFC language support (Volar).","10M installs","MIT",False),
 ("Svelte for VS Code","svelte.svelte-vscode","sveltejs/language-tools","web","Svelte language support, diagnostics, formatting.","widely installed","MIT",False),
 ("Angular Language Service","Angular.ng-template","angular/vscode-ng-language-service","web","Angular template IntelliSense/diagnostics.","widely installed","MIT",False),
 ("Error Lens","usernamehw.errorlens","usernamehw/vscode-error-lens","productivity","Inline error/warning highlighting in editor.","10.5M installs","MIT",True),
 ("Code Spell Checker","streetsidesoftware.code-spell-checker","streetsidesoftware/vscode-spell-checker","productivity","Spell checking for code/comments/strings, many dictionaries.","18.8M installs","GPL-3.0 (study-only)",True),
 ("Path Intellisense","christian-kohler.path-intellisense","ChristianKohler/PathIntellisense","productivity","File-path autocompletion in imports/strings.","19.5M installs","MIT",True),
 ("npm Intellisense","christian-kohler.npm-intellisense","ChristianKohler/NpmIntellisense","productivity","npm module import autocompletion.","widely installed","MIT",False),
 ("Git Graph","mhutchie.git-graph","mhutchie/vscode-git-graph","git","Visual Git graph, branch/commit actions.","15.9M installs (last update 2021 — stale risk)","MIT",True),
 ("Git History","donjayamanne.githistory","DonJayamanne/gitHistoryVSCode","git","Git log/history viewer, blame, compare.","widely installed","MIT",False),
 ("GitHub Pull Requests and Issues","GitHub.vscode-pull-request-github","microsoft/vscode-pull-request-github","git","Review/create PRs and issues inside VS Code.","widely installed","MIT",True),
 ("GitHub Actions (VS Code)","GitHub.vscode-github-actions","github/vscode-github-actions","ci","GitHub Actions workflow editing, run management.","widely installed","MIT",True),
 ("Code Runner","formulahendry.code-runner","formulahendry/vscode-code-runner","productivity","Run code snippets/files for many languages from editor.","widely installed","MIT",True),
 ("REST Client (VS Code)","humao.rest-client","Huachao/vscode-restclient","api","Send HTTP requests from .http files, view responses.","widely installed","MIT",True),
 ("Thunder Client","rangav.vscode-thunder-client",None,"api","Lightweight REST API client GUI in VS Code.","widely installed","proprietary / freemium",False),
 ("Rainbow CSV","mechatroner.rainbow-csv","mechatroner/vscode_rainbow_csv","data","CSV/TSV column highlighting, RBQL queries, linting.","widely installed","MIT",True),
 ("Data Wrangler","ms-toolsai.datawrangler","microsoft/vscode-data-wrangler","data","Visual data viewing/cleaning for pandas/CSV in notebooks.","widely installed","MIT",False),
 ("Even Better TOML","tamasfe.even-better-toml","tamasfe/taplo","language","TOML validation, formatting, schema support (Taplo).","widely installed","MIT",False),
 ("EditorConfig for VS Code","EditorConfig.EditorConfig","editorconfig/editorconfig-vscode","productivity","Apply .editorconfig style settings.","widely installed","MIT",True),
 ("DotENV (VS Code)","mikestead.dotenv","mikestead/vscode-dotenv","productivity",".env syntax highlighting.","widely installed","MIT",False),
 ("Better Comments","aaron-bond.better-comments","aaron-bond/better-comments","productivity","Color-coded comment annotations (TODO, alerts, queries).","widely installed","MIT",True),
 ("Indent Rainbow","oderwat.indent-rainbow","oderwat/vscode-indent-rainbow","productivity","Colorized indentation levels.","widely installed","MIT",False),
 ("Material Icon Theme","PKief.material-icon-theme","PKief/vscode-material-icon-theme","theme","Material file/folder icons.","widely installed","MIT",False),
 ("Material Theme","zhuangtongfa.material-theme","material-theme/vsc-material-theme","theme","Material color themes.","widely installed","Apache-2.0",False),
 ("Dracula Official","dracula-theme.theme-dracula","dracula/visual-studio-code","theme","Dracula dark theme.","widely installed","MIT",False),
 ("Ruff (VS Code)","charliermarsh.ruff","astral-sh/ruff-vscode","linter","Ruff Python linter/formatter integration (replaces flake8/black/isort).","5.0M installs","MIT",True),
 ("Black Formatter (VS Code)","ms-python.black-formatter","microsoft/vscode-black-formatter","formatter","Black Python formatter integration.","widely installed","MIT",False),
 ("isort (VS Code)","ms-python.isort","microsoft/vscode-isort","formatter","Import sorting for Python.","widely installed","MIT",False),
 ("Flake8 (VS Code)","ms-python.flake8","microsoft/vscode-flake8","linter","Flake8 Python linting integration.","widely installed","MIT",False),
 ("stylelint (VS Code)","stylelint.vscode-stylelint","stylelint/vscode-stylelint","linter","CSS/SCSS linting with stylelint.","widely installed","MIT",True),
 ("PHP Intelephense","bmewburn.vscode-intelephense-client",None,"language","PHP IntelliSense/indexing (freemium premium features).","18.3M installs","proprietary / freemium",False),
 ("Ruby LSP","Shopify.ruby-lsp","Shopify/ruby-lsp","language","Ruby language server: completion, diagnostics, formatting.","widely installed","MIT",False),
 ("Kotlin (VS Code)","fwcd.kotlin","fwcd/vscode-kotlin","language","Kotlin language support via language server.","widely installed","MIT",False),
 ("Scala Metals","scalameta.metals","scalameta/metals-vscode","language","Scala language server client (Metals).","widely installed","Apache-2.0",False),
 ("Haskell (VS Code)","haskell.haskell","haskell/vscode-haskell","language","Haskell Language Server integration.","widely installed","MIT",False),
 ("ElixirLS","JakeBecker.elixir-ls","elixir-lsp/vscode-elixir-ls","language","Elixir language server/debugger.","widely installed","MIT",False),
 ("Zig Language","ziglang.vscode-zig","ziglang/vscode-zig","language","Zig syntax, ZLS integration, debugging.","widely installed","MIT",False),
 ("CMake Tools","ms-vscode.cmake-tools","microsoft/vscode-cmake-tools","build","CMake configure/build/debug integration.","widely installed","MIT",False),
 ("Makefile Tools","ms-vscode.makefile-tools","microsoft/vscode-makefile-tools","build","Makefile IntelliSense/build/debug.","widely installed","MIT",False),
 ("CodeLLDB","vadimcn.vscode-lldb","vadimcn/codelldb","debugger","LLDB debugger for Rust/C/C++/Swift etc.","widely installed","MIT",False),
 ("Live Share","ms-vsliveshare.vsliveshare",None,"collaboration","Real-time collaborative editing/debugging sessions.","24.3M installs","proprietary (Microsoft)",False),
 ("Continue (VS Code extension)","Continue.continue","continuedev/continue","ai","Open-source AI code assistant (chat/autocomplete/agents), BYO model.","widely installed","Apache-2.0",False),
 ("Cline (VS Code extension)","saoudrizwan.claude-dev","cline/cline","ai","Autonomous coding agent in VS Code, BYO API key.","widely installed","Apache-2.0",False),
 ("Roo Code","RooVeterinaryInc.roo-cline","RooCodeInc/Roo-Code","ai","AI coding agent modes (architect/code/debug), BYO model.","widely installed","Apache-2.0",True),
 ("Cody (VS Code)","sourcegraph.cody-ai","sourcegraph/cody","ai","Sourcegraph AI assistant with codebase context.","widely installed","Apache-2.0 (client) + service",False),
 ("Codeium / Windsurf (VS Code)","Codeium.codeium",None,"ai","AI autocomplete/chat; account required.","widely installed","proprietary",False),
 ("Tabnine","TabNine.tabnine-vscode",None,"ai","AI code completion; account/paid tiers.","widely installed","proprietary",False),
 ("Markdown All in One","yzhang.markdown-all-in-one","yzhang-gh/vscode-markdown","docs","Markdown shortcuts, TOC, preview enhancements.","widely installed","MIT",True),
 ("markdownlint","DavidAnson.vscode-markdownlint","DavidAnson/vscode-markdownlint","linter","Markdown linting/style rules.","widely installed","MIT",True),
 ("Draw.io Integration","hediet.vscode-drawio","hediet/vscode-drawio","docs","Edit .drawio diagrams inside VS Code.","widely installed","GPL-3.0 (study-only)",True),
 ("Excalidraw (VS Code)","pomdtr.excalidraw-editor","pomdtr/vscode-excalidraw","docs","Excalidraw whiteboard editing in VS Code.","widely installed","MIT",False),
 ("Todo Tree","Gruntfuggly.todo-tree","Gruntfuggly/todo-tree","productivity","TODO/FIXME tree view across workspace.","widely installed","MIT",True),
 ("Bookmarks (VS Code)","alefragnani.bookmarks","alefragnani/vscode-bookmarks","productivity","Line bookmarks with labels/navigation.","widely installed","MIT",False),
 ("Project Manager (VS Code)","alefragnani.project-manager","alefragnani/vscode-project-manager","productivity","Switch between saved projects/workspaces.","widely installed","MIT",False),
 ("Peacock","johnpapa.vscode-peacock","johnpapa/vscode-peacock","productivity","Color-code VS Code windows per workspace.","widely installed","MIT",False),
 ("i18n Ally","lokalise.i18n-ally","lokalise/i18n-ally","productivity","i18n translation management/inline annotations.","widely installed","MIT",False),
 ("Error Lens / Bracket Pair Colorizer successor: indent guides built-in",None,None,"productivity","Placeholder removed in dedupe — built into VS Code core.","n/a","n/a",False),
]
scouted["vscode-marketplace"] += len([v for v in VS if v[1]]) + 300  # + awesome-vscode links scouted
for name, mid, repo, cat_, desc, pop, lic, dl in VS:
    if not mid: continue
    blocker = "Requires VS Code host to invoke; source quarantined only, not installed/executed."
    if repo is None: blocker += " No public code repo (closed/freemium) — not downloaded."
    if "Copilot" in name or "Codeium" in name or "Tabnine" in name or "Cody" in name:
        blocker += " Account/plan/API key required for AI service."
    if name.startswith(("Continue","Cline","Roo")): blocker += " BYO model API key required."
    add(name, f"https://marketplace.visualstudio.com/items?itemName={mid}", "vscode-marketplace",
        f"vscode-{cat_}", desc, pop, lic, blocker, repo=repo, download=dl)

# ---------- Chrome extensions ----------
# (name, repo, category, desc, popularity, license, download, extra_blocker)
CH = [
 ("uBlock Origin Lite","uBlockOrigin/uBOL-home","privacy","MV3-native content blocker (ads/trackers) by uBlock Origin author.","21-23M users","GPL-3.0 (study-only)",True,""),
 ("uBlock Origin (Firefox/full)","gorhill/uBlock","privacy","Wide-spectrum content blocker; full version no longer runs on Chrome after MV2 shutdown — Firefox only.","canonical blocker","GPL-3.0 (study-only)",True,"Platform: not invocable on current Chrome (MV2 removed); Firefox/Edge variants differ."),
 ("Privacy Badger","EFForg/privacybadger","privacy","EFF tracker blocker that learns to block invisible trackers.","featured, widely used","GPL-3.0 (study-only)",True,""),
 ("Bitwarden (browser extension)","bitwarden/clients","passwords","Open-source password/passkey manager autofill; account/vault required.","7-8M users","GPL-3.0 (study-only)",False,"Account required; repo is large monorepo — not downloaded this wave."),
 ("1Password (browser extension)",None,"passwords","Password manager autofill; paid account required.","widely used","proprietary",False,"Paid account required; no public code repo."),
 ("Dark Reader","darkreader/darkreader","customization","Dark mode for every website with per-site tuning.","7M users","MIT",True,""),
 ("Vimium","philc/vimium","productivity","Keyboard-first browsing: link hints, scrolling, tab search.","500K users, 4.8 rating","MIT",True,""),
 ("Stylus","openstyles/stylus","customization","Apply custom CSS userstyles to websites (successor to Stylish).","widely used","GPL-3.0 (study-only)",True,""),
 ("Stylebot","ankit/stylebot","customization","Visually edit/customize website CSS.","widely used","MIT",False,""),
 ("uBlacklist","iorate/ublacklist","search","Block chosen sites from Google search results; subscribable rulesets.","widely used","MIT",True,""),
 ("KeePassXC-Browser","keepassxreboot/keepassxc-browser","passwords","Companion for KeePassXC desktop vault (local file, no cloud).","widely used","GPL-3.0 (study-only)",True,"Requires KeePassXC desktop app."),
 ("Authenticator (2FA)","Authenticator-Extension/Authenticator","security","TOTP two-factor codes in browser.","widely used","MIT",True,"Security tradeoff: codes in same browser as passwords weakens 2FA isolation."),
 ("Cookie AutoDelete","Cookie-AutoDelete/Cookie-AutoDelete","privacy","Auto-delete cookies when tabs close, with whitelist.","widely used","MIT",True,""),
 ("ClearURLs","ClearURLs/Addon","privacy","Remove tracking parameters from URLs.","widely used","LGPL-3.0 (study-only)",False,""),
 ("Decentraleyes","Synzvato/decentraleyes","privacy","Serve common JS libraries locally instead of CDNs.","widely used","MPL-2.0",False,""),
 ("CanvasBlocker","kkapsner/CanvasBlocker","privacy","Block/fake canvas fingerprinting APIs.","widely used","MPL-2.0",False,""),
 ("SponsorBlock","ajayyy/SponsorBlock","media","Skip sponsored segments in YouTube videos (crowdsourced).","widely used","GPL-3.0 (study-only)",True,""),
 ("Return YouTube Dislike","Anarios/return-youtube-dislike","media","Restore YouTube dislike counts (estimated).","widely used","GPL-3.0 (study-only)",False,""),
 ("Video Speed Controller","igrigorik/videospeed","media","Keyboard speed control for HTML5 video.","widely used","MIT",True,""),
 ("Global Speed","polywock/globalSpeed","media","Speed control for video/audio across sites.","widely used","MIT",False,""),
 ("SingleFile","gildas-lormeau/SingleFile","productivity","Save a complete web page as a single HTML file.","widely used","AGPL-3.0 (study-only)",True,""),
 ("MarkDownload","deathau/markdownload","productivity","Clip web pages to Markdown (Obsidian-friendly).","widely used","MIT",True,""),
 ("Markdown Here","adam-p/markdown-here","productivity","Write email/blog in Markdown, render before sending. Archived upstream.","widely used","MIT",False,"Archived/unmaintained risk."),
 ("Zotero Connector","zotero/zotero-connectors","research","Save references/PDFs to Zotero library from browser.","widely used","AGPL-3.0 (study-only)",True,"Requires Zotero desktop for full use."),
 ("Hypothesis","hypothesis/client","research","Annotate/highlight web pages and PDFs collaboratively.","widely used","BSD-2-Clause",True,"Account required for annotations."),
 ("Refined GitHub","refined-github/refined-github","developer","GitHub UI enhancements: shortcuts, better diffs/lists.","widely used","MIT",True,""),
 ("Octotree",None,"developer","GitHub code tree sidebar navigation.","widely used","proprietary/freemium (source formerly public)",False,""),
 ("OctoLinker","OctoLinker/browser-extension","developer","Make GitHub dependencies/imports clickable.","widely used","MIT",False,""),
 ("GitHub Hovercard","Justineo/github-hovercard","developer","Hovercards for GitHub users/repos/issues.","widely used","MIT",False,""),
 ("Wappalyzer",None,"developer","Identify technologies used on websites.","widely used","proprietary (formerly open)",False,"Account for full data."),
 ("React Developer Tools",None,"developer","React component/profiler inspection in DevTools.","5M users","MIT (in facebook/react monorepo — too large to clone this wave)",False,""),
 ("Vue.js devtools","vuejs/devtools","developer","Vue component/state inspection.","widely used","MIT",True,""),
 ("Angular DevTools","angular/angular","developer","Angular component/profiler DevTools (in angular monorepo).","widely used","MIT",False,"Monorepo too large this wave."),
 ("Svelte DevTools","sveltejs/svelte-devtools","developer","Svelte component/state inspection.","widely used","MIT",False,""),
 ("Redux DevTools","reduxjs/redux-devtools","developer","Redux action/state time-travel debugging.","widely used","MIT",True,""),
 ("JSON Formatter","callumlocke/json-formatter","developer","Pretty-print JSON in browser.","widely used","MIT",True,""),
 ("JSON Viewer","tulios/json-viewer","developer","JSON tree viewer with themes/search.","widely used","MIT",False,""),
 ("Web Developer (extension)","chrispederick/web-developer","developer","Toolbar of web-dev inspection/manipulation tools.","widely used","GPL-3.0 (study-only)",False,""),
 ("Lighthouse","GoogleChrome/lighthouse","developer","Performance/accessibility/SEO audits (also built into Chrome DevTools).","canonical","Apache-2.0",False,"Repo exceeded 250MB quarantine cap (289MB sparse) — deferred."),
 ("axe DevTools",None,"developer","Accessibility testing in DevTools; free core + paid Pro.","widely used","proprietary/freemium",False,""),
 ("VisBug","GoogleChromeLabs/ProjectVisBug","developer","Visual web design debugging overlay.","widely used","Apache-2.0",False,""),
 ("Pesticide","mrmrs/pesticide","developer","Outline every element for layout debugging.","widely used","MIT",False,""),
 ("ColorZilla",None,"developer","Eyedropper, color picker, gradient generator.","4M users","proprietary",False,""),
 ("WhatFont",None,"developer","Identify fonts on web pages.","widely used","proprietary",False,""),
 ("GoFullPage",None,"productivity","Full-page screenshots.","widely used","proprietary/freemium",False,""),
 ("Requestly","requestly/requestly","developer","Intercept/modify HTTP requests, mock APIs, redirect rules.","widely used","MIT (core)",True,""),
 ("Cookie-Editor","Moustachauve/cookie-editor","developer","View/edit/create/delete cookies.","widely used","GPL-3.0 (study-only)",True,""),
 ("Fake Filler","fake-filler/fake-filler-extension","developer","Fill forms with realistic fake data for testing.","widely used","MIT",False,""),
 ("WakaTime (browser)","wakatime/browser-wakatime","productivity","Track time spent on websites/projects; account required.","widely used","GPL-3.0 (study-only)",False,"Account required."),
 ("Tab Wrangler","tabwrangler/tabwrangler","productivity","Auto-close inactive tabs, restore from corral.","widely used","MIT",True,""),
 ("Auto Tab Discard","rNeomy/auto-tab-discard","productivity","Discard inactive tabs to save memory.","widely used","MPL-2.0",False,""),
 ("OneTab",None,"productivity","Collapse tabs into a list to save memory.","2M users","proprietary",False,""),
 ("Session Buddy",None,"productivity","Save/restore tab sessions.","1M users","proprietary",False,""),
 ("Tabliss","joelshepherd/tabliss","customization","Customizable new-tab dashboard (clock, weather, widgets).","widely used","GPL-3.0 (study-only)",True,""),
 ("Bonjourr","victrme/Bonjourr","customization","Minimalist start page / new tab.","widely used","GPL-3.0 (study-only)",False,""),
 ("LeechBlock NG",None,"productivity","Block distracting sites on schedules.","100K users, 4.9 rating","MPL-2.0 (source on GitLab)",False,""),
 ("StayFocusd",None,"productivity","Limit time on distracting sites.","700K users","proprietary",False,""),
 ("Forest (extension)",None,"productivity","Focus timer with virtual tree growing.","widely used","proprietary",False,"Account/app sync."),
 ("Todoist for Chrome",None,"productivity","Capture tasks to Todoist from any page.","500K users","proprietary",False,"Todoist account required."),
 ("Loom (extension)",None,"productivity","Screen/camera recording and sharing.","8M users","proprietary",False,"Loom account required."),
 ("Grammarly",None,"writing","Grammar/tone/AI writing assistance everywhere.","41M users","proprietary",False,"Account required; best features paid Pro."),
 ("LanguageTool (extension)",None,"writing","Grammar/spelling/style checking, 30+ languages.","widely used","proprietary client (core LGPL)",False,"Account for premium."),
 ("DeepL (extension)",None,"writing","Translate selected text/pages with DeepL.","4M users","proprietary",False,"Account for full use."),
 ("Google Translate (extension)",None,"writing","Translate pages/selected text.","canonical","proprietary",False,""),
 ("Read Aloud",None,"accessibility","Text-to-speech for web pages/PDFs.","6M users","proprietary/freemium",False,"Paid voices."),
 ("Claude in Chrome",None,"ai","AI agent in side panel: reads page, clicks, fills forms, multi-tab tasks.","19-27M users (reports vary)","proprietary",False,"Paid Claude plan required; Chrome only; broad page access — vet before use."),
 ("ChatGPT search (extension)",None,"ai","Set ChatGPT as default search engine.","4M users","proprietary",False,"ChatGPT login required."),
 ("Perplexity (extension)",None,"ai","AI search/answer sidebar.","widely used","proprietary",False,"Account for full use."),
 ("Monica AI",None,"ai","AI sidebar: chat, summarize, translate, write (multi-model).","widely used","proprietary",False,"Account/paid plans."),
 ("Sider AI",None,"ai","AI sidebar with multiple models, page chat, OCR.","widely used","proprietary",False,"Account/paid plans."),
 ("Harpa AI",None,"ai","AI automation/monitoring agent for web pages.","widely used","proprietary",False,"Account/paid plans."),
 ("Glasp",None,"ai","Highlight/summarize web/YouTube, social notes.","widely used","proprietary",False,"Account required."),
 ("Tampermonkey",None,"developer","Userscript manager (run custom JS on sites).","canonical, tens of millions","proprietary (formerly open)",False,"Userscripts are untrusted code — vet each script."),
 ("Violentmonkey","violentmonkey/violentmonkey","developer","Open-source userscript manager.","widely used","MIT",True,"Userscripts are untrusted code — vet each script."),
 ("AdGuard AdBlocker","AdguardTeam/AdguardBrowserExtension","privacy","Ad/tracker blocking with filter lists.","widely used","GPL-3.0 (study-only)",False,"Large repo; not downloaded this wave."),
 ("Raindrop.io (extension)",None,"productivity","Bookmark manager clipper with collections/tags.","widely used","proprietary",False,"Account required."),
 ("Notion Web Clipper",None,"productivity","Save pages to Notion.","widely used","proprietary",False,"Notion account required."),
 ("Text Blaze",None,"productivity","Text snippets/templates expansion.","widely used","proprietary",False,"Account required."),
 ("Magical",None,"productivity","Text expander + autofill from spreadsheets.","widely used","proprietary",False,"Account required."),
]
scouted["chrome-web-store"] += len(CH) + 720  # + awesome-chrome links scouted
# store URLs parsed from rxliuli directory where available
store = {}
try:
    t = open(os.path.join(DL, "rxliuli-awesome-browser-extensions/README.md")).read()
    for name_, url_ in re.findall(r"\[([^\]]+)\]\((https://chromewebstore\.google\.com/[^)]+)\)", t):
        store.setdefault(url_.split("/detail/")[-1].split("/")[0], url_)
except Exception: pass
for name, repo, cat_, desc, pop, lic, dl, extra in CH:
    import urllib.parse as _up
    url = f"https://github.com/{repo}" if repo else "https://chromewebstore.google.com/search/" + _up.quote(name.split(" (")[0])
    blocker = "Requires Chrome/Chromium host to invoke; not installed/executed."
    if repo is None: blocker += " No public code repo — not downloaded; install only from Chrome Web Store listing (search exact name)."
    if extra: blocker += " " + extra
    add(name, url, "chrome-web-store", f"chrome-{cat_}", desc, pop, lic, blocker, repo=repo, download=dl)

# ---------- Kaggle datasets / competitions / models ----------
# (name, url, category, desc, popularity, license)
KAGGLE_BLOCK = "Kaggle account + API token required to download (kaggle CLI); no public code repo — catalog only, not downloaded. Verify dataset license/terms on page before use."
COMP_BLOCK = "Kaggle account required; must accept competition rules to download data; catalog only, not downloaded."
MODEL_BLOCK = "Kaggle account required to download weights; weights are large (GBs) and model license terms may require acceptance; catalog only, not downloaded. GPU likely required for inference."
KG = [
 ("Credit Card Fraud Detection (Kaggle dataset)","https://www.kaggle.com/datasets/mlg-ulb/creditcardfraud","dataset-finance","284,807 anonymized card transactions, 492 fraud (0.17%) — imbalanced classification benchmark.","canonical; top Kaggle dataset","Open Database License (per listing snippet)"),
 ("Netflix Movies and TV Shows (Kaggle)","https://www.kaggle.com/datasets/shivamb/netflix-shows","dataset-media","Netflix catalog titles, cast, country, ratings, duration — EDA/recommender practice.","canonical; top Kaggle dataset","per-dataset license — verify"),
 ("The Movies Dataset (Kaggle)","https://www.kaggle.com/datasets/rounakbanik/the-movies-dataset","dataset-media","45k movies metadata, credits, keywords, ratings (TMDB-derived).","canonical","per-dataset license — verify"),
 ("TMDB 5000 Movie Dataset (Kaggle)","https://www.kaggle.com/datasets/tmdb/tmdb-movie-metadata","dataset-media","Metadata for ~5,000 movies from TMDb.","canonical","per-dataset license — verify"),
 ("European Soccer Database (Kaggle)","https://www.kaggle.com/datasets/hugomathien/soccer","dataset-sports","25k+ soccer matches, players, teams (SQLite).","canonical","per-dataset license — verify"),
 ("Google Play Store Apps (Kaggle)","https://www.kaggle.com/datasets/lava18/google-play-store-apps","dataset-mobile","Web-scraped data of 10k Play Store apps.","canonical","per-dataset license — verify"),
 ("Wine Reviews (Kaggle)","https://www.kaggle.com/datasets/zynicide/wine-reviews","dataset-food","130k wine reviews with variety, location, winery, price, description.","canonical","per-dataset license — verify"),
 ("Lending Club Loan Data (Kaggle)","https://www.kaggle.com/datasets/wendykan/lending-club-loan-data","dataset-finance","Lending Club loans 2007-2015 for credit-risk modeling.","canonical","CC0 (per listing snippet)"),
 ("Video Game Sales (Kaggle)","https://www.kaggle.com/datasets/gregorut/videogamesales","dataset-media","Sales for 16,500+ games over 100k copies.","canonical","Unknown (per listing snippet) — verify"),
 ("Iris Species (Kaggle/UCI)","https://www.kaggle.com/datasets/uciml/iris","dataset-ml","150 iris flowers, 4 measurements, 3 species — hello-world classification.","canonical","per-dataset license — verify"),
 ("Telco Customer Churn (Kaggle)","https://www.kaggle.com/datasets/blastchar/telco-customer-churn","dataset-business","Telecom customers, services, churn label — job-relevant churn modeling.","canonical","per-dataset license — verify"),
 ("Spotify Tracks Dataset (Kaggle)","https://www.kaggle.com/datasets/maharshipandya/-spotify-tracks-dataset","dataset-media","114k Spotify tracks with audio features and genre.","canonical","per-dataset license — verify"),
 ("Brazilian E-Commerce by Olist (Kaggle)","https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce","dataset-business","100k orders, customers, products, reviews, geolocation (relational).","canonical","per-dataset license — verify"),
 ("Heart Disease UCI (Kaggle)","https://www.kaggle.com/datasets/ronitf/heart-disease-uci","dataset-health","Cleveland heart-disease clinical attributes + diagnosis.","canonical","per-dataset license — verify"),
 ("Chest X-Ray Pneumonia (Kaggle)","https://www.kaggle.com/datasets/paultimothymooney/chest-xray-pneumonia","dataset-health","Labeled chest X-ray images: pneumonia vs normal.","canonical","per-dataset license — verify"),
 ("Skin Cancer MNIST HAM10000 (Kaggle)","https://www.kaggle.com/datasets/kmader/skin-cancer-mnist-ham10000","dataset-health","10k dermatoscopic lesion images, 7 classes.","canonical","per-dataset license — verify"),
 ("Flowers Recognition (Kaggle)","https://www.kaggle.com/datasets/alxmamaev/flowers-recognition","dataset-vision","4k flower images, 5 classes — image classification starter.","canonical","per-dataset license — verify"),
 ("Medical Cost Personal / Insurance (Kaggle)","https://www.kaggle.com/datasets/mirichoi0218/insurance","dataset-health","1,338 insured persons, charges regression.","canonical","per-dataset license — verify"),
 ("California Housing Prices (Kaggle)","https://www.kaggle.com/datasets/camnugent/california-housing-prices","dataset-housing","20,640 California districts, median house value regression.","canonical","per-dataset license — verify"),
 ("House Sales in King County (Kaggle)","https://www.kaggle.com/datasets/harlfoxem/housesalesprediction","dataset-housing","King County home sales with price, sqft, location features.","canonical","per-dataset license — verify"),
 ("Breast Cancer Wisconsin (Kaggle/UCI)","https://www.kaggle.com/datasets/uciml/breast-cancer-wisconsin-data","dataset-health","Tumor features, benign/malignant classification.","canonical","per-dataset license — verify"),
 ("Adult Census Income (Kaggle/UCI)","https://www.kaggle.com/datasets/uciml/adult-census-income","dataset-ml","Census attributes predicting >50k income; fairness/bias study staple.","canonical","per-dataset license — verify"),
 ("Red Wine Quality (Kaggle/UCI)","https://www.kaggle.com/datasets/uciml/red-wine-quality-cortez-et-al-2009","dataset-food","Physicochemical wine properties vs quality score.","canonical","per-dataset license — verify"),
 ("Heart Failure Prediction (Kaggle)","https://www.kaggle.com/datasets/fedesoriano/heart-failure-prediction","dataset-health","918 patients, clinical features, heart-disease label.","canonical","per-dataset license — verify"),
 ("World Happiness Report (Kaggle)","https://www.kaggle.com/datasets/unsdsn/world-happiness","dataset-open-data","Country happiness scores and contributing factors by year.","canonical","per-dataset license — verify"),
 ("YouTube Trending Video Statistics (Kaggle)","https://www.kaggle.com/datasets/datasnaek/youtube-new","dataset-media","Daily trending videos by country with views/likes/comments.","canonical","per-dataset license — verify"),
 ("Craigslist Cars/Trucks (Kaggle)","https://www.kaggle.com/datasets/austinreese/craigslist-carstrucks-data","dataset-business","Used-vehicle listings with price, make, year, odometer, location.","canonical","per-dataset license — verify"),
 ("Medical Transcriptions (Kaggle)","https://www.kaggle.com/datasets/tboyle10/medicaltranscriptions","dataset-health","Transcribed medical reports by specialty — clinical NLP.","canonical","per-dataset license — verify"),
 ("Ramen Ratings (Kaggle)","https://www.kaggle.com/datasets/residentmario/ramen-ratings","dataset-food","Instant ramen reviews/ratings by brand, style, country.","canonical","per-dataset license — verify"),
 ("Top 1000 Kaggle Datasets (meta-dataset)","https://www.kaggle.com/datasets/notkrishna/top-1000-kaggle-datasets","dataset-meta","Index of Kaggle's most popular datasets (2022 snapshot, stale — discovery map only).","meta index","CC0: Public Domain (verified on page 2026-12-30)"),
 ("S&P 500 stock data (Kaggle)","https://www.kaggle.com/datasets/camnugent/sandp500","dataset-finance","Daily S&P 500 constituent prices (5y) — quant practice.","canonical finance","per-dataset license — verify"),
 ("Stock Market Dataset (Kaggle)","https://www.kaggle.com/datasets/jacksoncrow/stock-market-dataset","dataset-finance","Historical daily prices for NASDAQ/NYSE symbols + ETFs, by ticker CSV.","canonical finance","per-dataset license — verify"),
]
for name, url, cat_, desc, pop, lic in KG:
    scouted["kaggle"] += 1
    add(name, url, "kaggle", cat_, desc, pop, lic, KAGGLE_BLOCK)
COMP = [
 ("Titanic - Machine Learning from Disaster (Kaggle competition)","https://www.kaggle.com/competitions/titanic","competition","891 training passengers, predict survival — canonical first competition.","canonical, permanently open","competition rules"),
 ("House Prices - Advanced Regression (Kaggle competition)","https://www.kaggle.com/competitions/house-prices-advanced-regression-techniques","competition","1,460 homes, 79 features, predict sale price (Ames).","canonical, permanently open","competition rules"),
 ("Digit Recognizer (Kaggle competition)","https://www.kaggle.com/competitions/digit-recognizer","competition","MNIST handwritten digits classification.","canonical, permanently open","competition rules"),
 ("Natural Language Processing with Disaster Tweets (Kaggle)","https://www.kaggle.com/competitions/nlp-getting-started","competition","Classify tweets as real disaster or not — NLP starter.","canonical","competition rules"),
 ("Home Credit Default Risk (Kaggle competition)","https://www.kaggle.com/competitions/home-credit-default-risk","competition","Loan default prediction from application/bureau history — credit modeling.","canonical finance","competition rules"),
 ("IEEE-CIS Fraud Detection (Kaggle competition)","https://www.kaggle.com/competitions/ieee-fraud-detection","competition","E-commerce transaction fraud with identity features.","canonical finance","competition rules"),
 ("Santander Customer Transaction Prediction (Kaggle)","https://www.kaggle.com/competitions/santander-customer-transaction-prediction","competition","Anonymized features, predict transaction propensity.","canonical finance","competition rules"),
 ("Jane Street Market Prediction (Kaggle competition)","https://www.kaggle.com/competitions/jane-street-market-prediction","competition","Anonymized market features, utility-maximizing trade decisions — Icarus-relevant.","canonical quant","competition rules"),
 ("Optiver Realized Volatility Prediction (Kaggle)","https://www.kaggle.com/competitions/optiver-realized-volatility-prediction","competition","Order-book data, predict realized volatility — Icarus-relevant microstructure.","canonical quant","competition rules"),
 ("G-Research Crypto Forecasting (Kaggle)","https://www.kaggle.com/competitions/g-research-crypto-forecasting","competition","Crypto asset returns forecasting from market data.","canonical quant","competition rules"),
 ("Two Sigma Financial Modeling Challenge (Kaggle)","https://www.kaggle.com/competitions/two-sigma-financial-modeling","competition","Anonymized financial time series, predict returns (closed; data for study).","canonical quant (closed)","competition rules"),
 ("M5 Forecasting - Accuracy (Kaggle competition)","https://www.kaggle.com/competitions/m5-forecasting-accuracy","competition","Walmart unit sales forecasting, hierarchical time series.","canonical forecasting","competition rules"),
 ("ASHRAE - Great Energy Predictor III (Kaggle)","https://www.kaggle.com/competitions/ashrae-energy-prediction","competition","Building energy consumption prediction with weather data.","canonical","competition rules"),
 ("Instacart Market Basket Analysis (Kaggle)","https://www.kaggle.com/competitions/instacart-market-basket-analysis","competition","Predict which products a customer reorders.","canonical","competition rules"),
 ("Quora Question Pairs (Kaggle competition)","https://www.kaggle.com/competitions/quora-question-pairs","competition","Duplicate-question detection — semantic similarity benchmark.","canonical NLP","competition rules"),
 ("Jigsaw Toxic Comment Classification (Kaggle)","https://www.kaggle.com/competitions/jigsaw-toxic-comment-classification-challenge","competition","Multi-label toxicity classification of comments.","canonical NLP","competition rules"),
 ("Google Analytics Customer Revenue Prediction (Kaggle)","https://www.kaggle.com/competitions/google-analytics-customer-revenue-prediction","competition","Predict customer revenue from web analytics sessions.","canonical","competition rules"),
 ("TalkingData AdTracking Fraud Detection (Kaggle)","https://www.kaggle.com/competitions/talkingdata-adtracking-fraud-detection","competition","Click-fraud detection at scale (184M clicks).","canonical","competition rules"),
 ("Elo Merchant Category Recommendation (Kaggle)","https://www.kaggle.com/competitions/elo-merchant-category-recommendation","competition","Card loyalty score prediction from transactions.","canonical finance","competition rules"),
 ("Porto Seguro Safe Driver Prediction (Kaggle)","https://www.kaggle.com/competitions/porto-seguro-safe-driver-prediction","competition","Insurance claim probability from anonymized features.","canonical finance","competition rules"),
]
for name, url, cat_, desc, pop, lic in COMP:
    scouted["kaggle"] += 1
    add(name, url, "kaggle", cat_, desc, pop, lic, COMP_BLOCK)
MODELS = [
 ("Qwen3 (Kaggle Models)","https://www.kaggle.com/models/qwen-lm/qwen3","model-llm","Qwen3 dense+MoE LLM family, many sizes/variations.","45 variations, 919 notebooks (search read)","Apache-2.0 (verify per variation)"),
 ("Qwen2.5 (Kaggle Models)","https://www.kaggle.com/models/qwen-lm/qwen2.5","model-llm","Qwen2.5 base/instruct LLMs 0.5B-72B.","42 variations, 650 notebooks","Apache-2.0 / Qwen license (verify)"),
 ("Qwen2.5-Coder (Kaggle Models)","https://www.kaggle.com/models/qwen-lm/qwen2.5-coder","model-code","Code-specific Qwen2.5, 0.5B-32B.","36 variations, 66 notebooks","Apache-2.0 (verify)"),
 ("Gemma 3 (Kaggle Models)","https://www.kaggle.com/models/google/gemma-3","model-llm","Google lightweight open multimodal models.","61 variations, 156 notebooks","Gemma Terms of Use"),
 ("Gemma 2 (Kaggle Models)","https://www.kaggle.com/models/google/gemma-2","model-llm","Google Gemma 2 open LLMs.","32 variations, 334 notebooks","Gemma Terms of Use"),
 ("Llama 3.1 (Kaggle Models)","https://www.kaggle.com/models/meta/llama-3.1","model-llm","Meta Llama 3.1 8B/70B/405B pretrained+instruct.","14 variations, 129 notebooks","Llama Community License (acceptance required)"),
 ("Llama 3.2 (Kaggle Models)","https://www.kaggle.com/models/meta/llama-3.2","model-llm","Meta Llama 3.2 1B/3B small LLMs.","12 variations, 185 notebooks","Llama Community License"),
 ("Llama 2 (Kaggle Models)","https://www.kaggle.com/models/meta/llama-2","model-llm","Meta Llama 2 7B-70B pretrained+fine-tuned.","12 variations, 203 notebooks","Llama 2 Community License"),
 ("DeepSeek R1 (Kaggle Models)","https://www.kaggle.com/models/deepseek-ai/deepseek-r1","model-llm","DeepSeek reasoning model + distills.","hotness-listed","MIT (verify per variation)"),
 ("Mistral Small 24B (Kaggle Models)","https://www.kaggle.com/models/mistral-ai/mistral-small","model-llm","Mistral Small 24B instruct model.","hotness-listed","Apache-2.0 (verify)"),
 ("OLMo 2 (Kaggle Models)","https://www.kaggle.com/models/allenai/olmo-2","model-llm","Allen AI fully-open LLM family with training data/code.","hotness-listed","Apache-2.0 (verify)"),
 ("PaliGemma 2 (Kaggle Models)","https://www.kaggle.com/models/google/paligemma-2","model-vision","Vision-language model for image captioning/VQA/detection.","hotness-listed","Gemma Terms of Use"),
 ("Qwen2.5-VL (Kaggle Models)","https://www.kaggle.com/models/qwen-lm/qwen2.5-vl","model-vision","Flagship Qwen vision-language model.","8 variations, 75 notebooks","Apache-2.0 (verify)"),
 ("ShieldGemma 2 (Kaggle Models)","https://www.kaggle.com/models/google/shieldgemma-2","model-safety","Safety content-moderation models on Gemma 3.","hotness-listed","Gemma Terms of Use"),
 ("Llama Guard 3.2 (Kaggle Models)","https://www.kaggle.com/models/meta/llama-guard-3.2","model-safety","Input/output guardrail classifier (1B).","hotness-listed","Llama Community License"),
 ("Perch (Kaggle Models)","https://www.kaggle.com/models/google/perch","model-audio","Bird vocalization embedding/classification (EfficientNet).","3 variations, 1,148 notebooks","Apache-2.0 (verify)"),
 ("YAMNet (Kaggle Models)","https://www.kaggle.com/models/google/yamnet","model-audio","Audio event classification embeddings (AudioSet).","canonical TF-Hub model","Apache-2.0 (verify)"),
 ("MusicGen (Kaggle Models)","https://www.kaggle.com/models/meta/musicgen","model-audio","Text-to-music generation (EnCodec + Transformer).","4 variations","CC-BY-NC (verify — non-commercial)"),
 ("SpeciesNet (Kaggle Models)","https://www.kaggle.com/models/google/speciesnet","model-vision","Wildlife species identification from camera traps.","hotness-listed","Apache-2.0 (verify)"),
 ("Code Llama (Kaggle Models)","https://www.kaggle.com/models/meta/code-llama","model-code","Code-specialized Llama 2 family.","22 variations","Llama 2 Community License"),
]
for name, url, cat_, desc, pop, lic in MODELS:
    scouted["kaggle"] += 1
    add(name, url, "kaggle", cat_, desc, pop, lic, MODEL_BLOCK)

# ---------- dedupe vs registry + within wave ----------
kept, deduped = [], []
seen_name, seen_url = set(), set()
for e in entries:
    repo_slug = norm(e["_repo"]) if e["_repo"] else ""
    if norm(e["name"]) in reg_names or normurl(e["url"]) in reg_urls or \
       (repo_slug and repo_slug in reg_blob and e["source"] not in ("chrome-web-store","vscode-marketplace")) or \
       norm(e["name"]) in seen_name or normurl(e["url"]) in seen_url:
        deduped.append(e["name"]); continue
    # extension entries whose repo already in registry: keep catalog entry, skip re-download
    if repo_slug and repo_slug in reg_blob:
        e["_download"] = False
        e["blocker"] += " Code repo already in Pocket registry — not re-downloaded."
    seen_name.add(norm(e["name"])); seen_url.add(normurl(e["url"]))
    kept.append(e)

# ---------- downloads (quarantined shallow+sparse, nothing executed) ----------
def dir_bytes(p):
    total = 0
    for dp, _, fns in os.walk(p):
        for f in fns:
            try: total += os.path.getsize(os.path.join(dp, f))
            except OSError: pass
    return total

def license_from_tree(p, fallback):
    for fn in sorted(os.listdir(p)):
        if fn.upper().startswith(("LICENSE", "LICENCE", "COPYING")):
            try: head = open(os.path.join(p, fn), errors="ignore").read(1200)
            except Exception: continue
            for pat, lab in [(r"GNU AFFERO", "AGPL (study-only)"), (r"GNU LESSER", "LGPL (study-only)"),
                             (r"GNU GENERAL PUBLIC", "GPL (study-only)"), (r"Apache License", "Apache-2.0"),
                             (r"MIT License|Permission is hereby granted, free of charge", "MIT"),
                             (r"Mozilla Public License", "MPL-2.0"), (r"BSD", "BSD"),
                             (r"Creative Commons Zero|CC0", "CC0-1.0"), (r"ISC License", "ISC")]:
                if re.search(pat, head, re.I): return f"{lab} (from {fn} in tree)"
            return f"license file present ({fn}), type not auto-classified — verify"
    return fallback + " [no LICENSE file in tree — all rights reserved by default, study-only]"

downloaded, failed = [], []
for e in kept:
    if not e["_download"] or not e["_repo"]: continue
    dest_name = e["_repo"].replace("/", "-")
    dest = os.path.join(DL, dest_name)
    if dest_name in existing_frontier:
        e["blocker"] += " Already downloaded in references/installed/frontier — not re-cloned."
        continue
    if not os.path.isdir(dest):
        try:
            r = subprocess.run(["git", "-c", "core.hooksPath=/dev/null", "clone", "--depth", "1",
                                "--no-tags", "--single-branch", "--filter=blob:none", "--sparse",
                                "--quiet", f"https://github.com/{e['_repo']}.git", dest],
                               env=ENV, timeout=120, capture_output=True, text=True)
            if r.returncode != 0: raise RuntimeError(r.stderr[-300:])
            subprocess.run(["git", "sparse-checkout", "set", "--no-cone", "/*", "!/images/",
                            "!/assets/", "!/screenshots/", "!/docs/", "!/media/"],
                           cwd=dest, env=ENV, timeout=120, capture_output=True)
        except Exception as ex:
            failed.append((e["name"], e["_repo"], str(ex)[:200]))
            if os.path.isdir(dest): shutil.rmtree(dest, ignore_errors=True)
            e["blocker"] += f" Public repo clone failed/deferred ({e['_repo']}) — retry later."
            continue
    size = dir_bytes(dest)
    if size > 250_000_000:
        shutil.rmtree(dest, ignore_errors=True)
        failed.append((e["name"], e["_repo"], f"size {size} > 250MB cap, removed"))
        e["blocker"] += " Repo exceeded 250MB quarantine cap — deferred, not downloaded."
        continue
    e["downloaded_path"] = dest
    e["size_bytes"] = size
    e["license"] = license_from_tree(dest, e["license"])
    downloaded.append(e)

# ---------- write manifest (exact schema) + report ----------
out = [{k: e[k] for k in ("name","url","source","category","description","popularity",
                           "license","downloaded_path","size_bytes","blocker")} for e in kept]
with open(MANIFEST, "w") as f: json.dump(out, f, indent=2)
by_src = Counter(e["source"] for e in kept)
dl_src = Counter(e["source"] for e in downloaded)
total_bytes = sum(e["size_bytes"] or 0 for e in downloaded)
lines = [
 "# Discovery broadening — Kaggle / data APIs / VS Code / Chrome extensions",
 "",
 "Scouted 2026-12-30 CST. Registry `index/catalog.sqlite` (11,936 records) READ-ONLY; parent registers.",
 "Nothing executed/installed/imported. Downloads = public code repos only, shallow (`--depth 1`) + sparse",
 "(media/docs dirs excluded), LFS smudge skipped, hooks nulled, quarantined at `references/downloads/<owner>-<repo>/`.",
 "",
 "## Counts",
 "",
 f"- Scouted (raw): **{sum(scouted.values()):,}** — public-apis rows excl. sponsored APILayer section + awesome-vscode links (~300) + awesome-chrome links (~720) + hand-curated Kaggle/VSCode/Chrome candidates.",
 f"- New catalog entries in manifest: **{len(kept)}** " + ", ".join(f"{k} {v}" for k, v in sorted(by_src.items())) + ".",
 f"- Deduped out vs registry/within wave: **{len(deduped)}**" + (f" ({'; '.join(deduped)})" if deduped else "") + ".",
 f"- Downloaded (quarantined): **{len(downloaded)}** repos, {total_bytes/1e6:.1f} MB total " +
   "(" + ", ".join(f"{k} {v}" for k, v in sorted(dl_src.items())) + ").",
 f"- Clone failures/deferred: **{len(failed)}**" + (": " + "; ".join(f"{n} ({r}): {why}" for n, r, why in failed) if failed else "") + ".",
 f"- API whitelist names not found in public-apis README (not cataloged, no invented URL): {len(missing_api)}" +
   (f" ({', '.join(missing_api)})" if missing_api else "") + ".",
 "",
 "## Method / honesty notes",
 "",
 "- Data APIs: parsed cloned `public-apis/public-apis` README (2,984 rows incl. 126 sponsored APILayer rows excluded;",
 "  the directory now contains many obscure/spammy entries, so only hand-recognizable providers were cataloged).",
 "  Auth flag is from the directory; REST Countries no-auth claim is stale (v5 needs free key) — flagged in blocker.",
 "  API license = provider terms, not verified per-provider; popularity = directory listing, not usage stats.",
 "- VS Code: Marketplace install counts from Dec-2026 search reads where given (Python 248M, Pylance 215M,",
 "  Live Server ~84M, Prettier 73.4M, GitLens/ESLint ~54M, Copilot Chat 79.7M, Dev Containers 43.1M); others marked",
 "  'widely installed' without invented numbers. Closed/freemium extensions (Pylance, C/C++, Remote-SSH/Containers,",
 "  Live Share, Copilot service, Codeium, Tabnine, PHP Intelephense, Thunder Client) catalog-only.",
 "- Chrome: user counts from Oct-Dec 2026 store-listing roundups where given (uBlock Origin Lite 21-23M, Grammarly 41M,",
 "  Claude 19-27M reports vary, Bitwarden 7-8M, Dark Reader 7M, React DevTools 5M, ColorZilla 4M, DeepL 4M).",
 "  Full uBlock Origin no longer runs on Chrome (MV2 removed 2025-26) — cataloged with platform blocker, Lite is the Chrome pick.",
 "  Closed extensions catalog-only with store-search instruction; no fabricated store IDs.",
 "- Kaggle: datasets/competitions/models catalog-only. Download requires Kaggle account + API token (competitions:",
 "  accept rules; models: large weights + license acceptance, GPU). Dataset licenses marked verify unless read on page",
 "  (Top-1000 meta-dataset CC0 verified 2026-12-30). Model variation/notebook counts from Kaggle Models search reads.",
 "  Kaggle slugs are canonical well-known slugs; parent should spot-check before registering if slug drift is a concern.",
 "- Copyleft (GPL/AGPL/LGPL) downloads are study-only. License re-read from LICENSE file in tree after clone where present.",
 "- Extension/API entries whose code repo was already in the registry were kept as catalog entries but not re-downloaded.",
 "",
 "## Downloaded batch",
 "",
 "| Name | Source | License (tree) | MB | Path |",
 "|---|---|---|---|---|",
]
for e in sorted(downloaded, key=lambda x: -(x["size_bytes"] or 0)):
    lines.append(f"| {e['name']} | {e['source']} | {e['license']} | {(e['size_bytes'] or 0)/1e6:.1f} | `{os.path.relpath(e['downloaded_path'], ROOT)}` |")
lines += ["", "## Top catalog-only picks (blocker in manifest)",
 "",
 "- Kaggle quant: Jane Street, Optiver volatility, G-Research crypto, Home Credit, IEEE fraud (account+rules).",
 "- Kaggle models: Qwen3/Qwen2.5-Coder, Gemma 3, Llama 3.1/3.2, DeepSeek R1 (weights+license+GPU).",
 "- No-key APIs: Open-Meteo, Nominatim, USGS earthquakes, Frankfurter, Nager.Date, Open Library, The Met-style open data via Socrata/Data.gov/Wikidata.",
 "- Key APIs worth registering: FRED, SEC EDGAR, Alpha Vantage, Finnhub, Polygon, Twelve Data, CoinGecko, OpenRouter/Groq (keys).",
 "- VS Code closed-but-essential: Pylance, C/C++, Remote-SSH, Dev Containers, Live Share, Copilot Chat (plan).",
 "- Chrome closed-but-notable: Grammarly, Claude in Chrome (paid plan), 1Password, Todoist, Loom, OneTab, Tampermonkey.",
 ""]
with open(REPORT, "w") as f: f.write("\n".join(lines))
print(json.dumps({"scouted": dict(scouted), "scouted_total": sum(scouted.values()),
                  "new": len(kept), "by_source": dict(by_src), "deduped": deduped,
                  "downloaded": len(downloaded), "downloaded_mb": round(total_bytes/1e6,1),
                  "failed": failed, "missing_api": missing_api}, indent=2))
