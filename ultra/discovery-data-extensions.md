# Discovery broadening — Kaggle / data APIs / VS Code / Chrome extensions

Scouted 2026-12-30 CST. Registry `index/catalog.sqlite` (11,936 records) READ-ONLY; parent registers.
Nothing executed/installed/imported. Downloads = public code repos only, shallow (`--depth 1`) + sparse
(media/docs dirs excluded), LFS smudge skipped, hooks nulled, quarantined at `references/downloads/<owner>-<repo>/`.

## Counts

- Scouted (raw): **4,112** — public-apis rows excl. sponsored APILayer section + awesome-vscode links (~300) + awesome-chrome links (~720) + hand-curated Kaggle/VSCode/Chrome candidates.
- New catalog entries in manifest: **540** chrome-web-store 82, data-api-directory 307, kaggle 72, vscode-marketplace 79.
- Deduped out vs registry/within wave: **0**.
- Downloaded (quarantined): **71** repos, 854.3 MB total (chrome-web-store 28, data-api-directory 12, vscode-marketplace 31).
- Clone failures/deferred: **2**: APIs.guru API (APIs-guru/openapi-directory): size 805191643 > 250MB cap, removed; Roo Code (RooCodeInc/Roo-Code): Command '['git', 'sparse-checkout', 'set', '--no-cone', '/*', '!/images/', '!/assets/', '!/screenshots/', '!/docs/', '!/media/']' timed out after 120 seconds.
- API whitelist names not found in public-apis README (not cataloged, no invented URL): 0.

## Method / honesty notes

- Data APIs: parsed cloned `public-apis/public-apis` README (2,984 rows incl. 126 sponsored APILayer rows excluded;
  the directory now contains many obscure/spammy entries, so only hand-recognizable providers were cataloged).
  Auth flag is from the directory; REST Countries no-auth claim is stale (v5 needs free key) — flagged in blocker.
  API license = provider terms, not verified per-provider; popularity = directory listing, not usage stats.
- VS Code: Marketplace install counts from Dec-2026 search reads where given (Python 248M, Pylance 215M,
  Live Server ~84M, Prettier 73.4M, GitLens/ESLint ~54M, Copilot Chat 79.7M, Dev Containers 43.1M); others marked
  'widely installed' without invented numbers. Closed/freemium extensions (Pylance, C/C++, Remote-SSH/Containers,
  Live Share, Copilot service, Codeium, Tabnine, PHP Intelephense, Thunder Client) catalog-only.
- Chrome: user counts from Oct-Dec 2026 store-listing roundups where given (uBlock Origin Lite 21-23M, Grammarly 41M,
  Claude 19-27M reports vary, Bitwarden 7-8M, Dark Reader 7M, React DevTools 5M, ColorZilla 4M, DeepL 4M).
  Full uBlock Origin no longer runs on Chrome (MV2 removed 2025-26) — cataloged with platform blocker, Lite is the Chrome pick.
  Closed extensions catalog-only with store-search instruction; no fabricated store IDs.
- Kaggle: datasets/competitions/models catalog-only. Download requires Kaggle account + API token (competitions:
  accept rules; models: large weights + license acceptance, GPU). Dataset licenses marked verify unless read on page
  (Top-1000 meta-dataset CC0 verified 2026-12-30). Model variation/notebook counts from Kaggle Models search reads.
  Kaggle slugs are canonical well-known slugs; parent should spot-check before registering if slug drift is a concern.
- Copyleft (GPL/AGPL/LGPL) downloads are study-only. License re-read from LICENSE file in tree after clone where present.
- Extension/API entries whose code repo was already in the registry were kept as catalog entries but not re-downloaded.

## Downloaded batch

| Name | Source | License (tree) | MB | Path |
|---|---|---|---|---|
| Kroki API | data-api-directory | MIT (from LICENSE in tree) | 122.6 | `references/downloads/yuzutech-kroki` |
| GitHub Pull Requests and Issues | vscode-marketplace | MIT (from LICENSE in tree) | 117.3 | `references/downloads/microsoft-vscode-pull-request-github` |
| uBlock Origin Lite | chrome-web-store | GPL (study-only) (from LICENSE in tree) | 78.6 | `references/downloads/uBlockOrigin-uBOL-home` |
| GitLens | vscode-marketplace | MIT (from LICENSE in tree) | 64.1 | `references/downloads/gitkraken-vscode-gitlens` |
| Jupyter (VS Code) | vscode-marketplace | MIT (from LICENSE in tree) | 52.1 | `references/downloads/microsoft-vscode-jupyter` |
| Frankfurter API | data-api-directory | MIT (from LICENSE in tree) | 49.2 | `references/downloads/hakanensari-frankfurter` |
| Hypothesis | chrome-web-store | license file present (LICENSE), type not auto-classified — verify | 32.1 | `references/downloads/hypothesis-client` |
| Rainbow CSV | vscode-marketplace | MIT (from LICENSE in tree) | 30.8 | `references/downloads/mechatroner-vscode_rainbow_csv` |
| Docker (VS Code) | vscode-marketplace | MIT (from LICENSE.md in tree) | 29.4 | `references/downloads/microsoft-vscode-docker` |
| wttr.in API | data-api-directory | Apache-2.0 (from LICENSE in tree) | 25.4 | `references/downloads/chubin-wttr.in` |
| awesome-vscode (directory) | vscode-marketplace | CC0-1.0 (from LICENSE in tree) | 20.2 | `references/downloads/viatsko-awesome-vscode` |
| Privacy Badger | chrome-web-store | license file present (LICENSE), type not auto-classified — verify | 18.0 | `references/downloads/EFForg-privacybadger` |
| Python (VS Code) | vscode-marketplace | MIT (from LICENSE in tree) | 17.6 | `references/downloads/microsoft-vscode-python` |
| Redux DevTools | chrome-web-store | MIT (from LICENSE.md in tree) | 17.6 | `references/downloads/reduxjs-redux-devtools` |
| uBlock Origin (Firefox/full) | chrome-web-store | GPL (study-only) (from LICENSE.txt in tree) | 16.3 | `references/downloads/gorhill-uBlock` |
| Code Spell Checker | vscode-marketplace | GPL (study-only) (from LICENSE in tree) | 14.6 | `references/downloads/streetsidesoftware-vscode-spell-checker` |
| stylelint (VS Code) | vscode-marketplace | MIT (from LICENSE in tree) | 10.2 | `references/downloads/stylelint-vscode-stylelint` |
| SingleFile | chrome-web-store | AGPL (study-only) (from LICENSE in tree) | 8.4 | `references/downloads/gildas-lormeau-SingleFile` |
| Open-Meteo API | data-api-directory | AGPL (study-only) (from LICENSE in tree) | 6.9 | `references/downloads/open-meteo-open-meteo` |
| REST Countries API | data-api-directory | MPL-2.0 (from LICENSE in tree) | 6.2 | `references/downloads/restcountries-restcountries` |
| Dark Reader | chrome-web-store | MIT (from LICENSE in tree) | 6.2 | `references/downloads/darkreader-darkreader` |
| KeePassXC-Browser | chrome-web-store | GPL (study-only) (from LICENSE in tree) | 5.3 | `references/downloads/keepassxreboot-keepassxc-browser` |
| Kubernetes (VS Code) | vscode-marketplace | Apache-2.0 (from LICENSE in tree) | 4.9 | `references/downloads/Azure-vscode-kubernetes-tools` |
| Draw.io Integration | vscode-marketplace | GPL (study-only) (from LICENSE.md in tree) | 4.8 | `references/downloads/hediet-vscode-drawio` |
| Refined GitHub | chrome-web-store | MIT (from license in tree) | 4.7 | `references/downloads/refined-github-refined-github` |
| Stylus | chrome-web-store | GPL (study-only) (from LICENSE in tree) | 4.6 | `references/downloads/openstyles-stylus` |
| Violentmonkey | chrome-web-store | MIT (from LICENSE in tree) | 4.4 | `references/downloads/violentmonkey-violentmonkey` |
| Git Graph | vscode-marketplace | MIT (from LICENSE in tree) | 4.1 | `references/downloads/mhutchie-vscode-git-graph` |
| EndOfLife.date API | data-api-directory | MIT (from LICENSE in tree) | 4.0 | `references/downloads/endoflife-date-endoflife.date` |
| Cookie-Editor | chrome-web-store | GPL (study-only) (from LICENSE in tree) | 4.0 | `references/downloads/Moustachauve-cookie-editor` |
| Tailwind CSS IntelliSense | vscode-marketplace | MIT [no LICENSE file in tree — all rights reserved by default, study-only] | 4.0 | `references/downloads/tailwindlabs-tailwindcss-intellisense` |
| Zotero Connector | chrome-web-store | AGPL (study-only) (from COPYING in tree) | 3.9 | `references/downloads/zotero-zotero-connectors` |
| Go (VS Code) | vscode-marketplace | MIT (from LICENSE in tree) | 3.7 | `references/downloads/golang-vscode-go` |
| SponsorBlock | chrome-web-store | GPL (study-only) (from LICENSE in tree) | 3.7 | `references/downloads/ajayyy-SponsorBlock` |
| Better Comments | vscode-marketplace | MIT (from LICENSE.md in tree) | 3.5 | `references/downloads/aaron-bond-better-comments` |
| LibreTranslate API | data-api-directory | AGPL (study-only) (from LICENSE in tree) | 3.5 | `references/downloads/LibreTranslate-LibreTranslate` |
| Cookie AutoDelete | chrome-web-store | MIT (from LICENSE in tree) | 3.5 | `references/downloads/Cookie-AutoDelete-Cookie-AutoDelete` |
| Httpbin API | data-api-directory | ISC (from LICENSE in tree) | 3.4 | `references/downloads/postmanlabs-httpbin` |
| Vue.js devtools | chrome-web-store | MIT (from LICENSE in tree) | 3.1 | `references/downloads/vuejs-devtools` |
| Nager.Date API | data-api-directory | MIT (from LICENSE in tree) | 2.7 | `references/downloads/nager-Nager.Date` |
| Python Debugger | vscode-marketplace | MIT (from LICENSE in tree) | 2.2 | `references/downloads/microsoft-vscode-python-debugger` |
| Tabliss | chrome-web-store | GPL (study-only) (from LICENSE.txt in tree) | 2.1 | `references/downloads/joelshepherd-tabliss` |
| Video Speed Controller | chrome-web-store | MIT (from LICENSE in tree) | 2.1 | `references/downloads/igrigorik-videospeed` |
| Authenticator (2FA) | chrome-web-store | MIT (from LICENSE in tree) | 2.0 | `references/downloads/Authenticator-Extension-Authenticator` |
| Tab Wrangler | chrome-web-store | GPL (study-only) (from LICENSE.txt in tree) | 1.9 | `references/downloads/tabwrangler-tabwrangler` |
| MarkDownload | chrome-web-store | Apache-2.0 (from LICENSE in tree) | 1.9 | `references/downloads/deathau-markdownload` |
| ESLint (VS Code) | vscode-marketplace | MIT (from License.txt in tree) | 1.9 | `references/downloads/microsoft-vscode-eslint` |
| JSONPlaceholder API | data-api-directory | MIT (from LICENSE in tree) | 1.8 | `references/downloads/typicode-jsonplaceholder` |
| Todo Tree | vscode-marketplace | MIT (from License.txt in tree) | 1.7 | `references/downloads/Gruntfuggly-todo-tree` |
| Terraform (VS Code) | vscode-marketplace | MPL-2.0 (from LICENSE in tree) | 1.5 | `references/downloads/hashicorp-vscode-terraform` |
| REST Client (VS Code) | vscode-marketplace | MIT (from LICENSE in tree) | 1.5 | `references/downloads/Huachao-vscode-restclient` |
| GitHub Actions (VS Code) | vscode-marketplace | MIT (from LICENSE in tree) | 1.5 | `references/downloads/github-vscode-github-actions` |
| uBlacklist | chrome-web-store | MIT (from LICENSE.txt in tree) | 1.4 | `references/downloads/iorate-ublacklist` |
| Prettier (VS Code) | vscode-marketplace | MIT (from LICENSE in tree) | 1.3 | `references/downloads/prettier-prettier-vscode` |
| Vimium | chrome-web-store | MIT [no LICENSE file in tree — all rights reserved by default, study-only] | 1.3 | `references/downloads/philc-vimium` |
| Live Server | vscode-marketplace | MIT (from LICENSE in tree) | 1.1 | `references/downloads/ritwickdey-vscode-live-server` |
| Markdown All in One | vscode-marketplace | MIT (from LICENSE in tree) | 1.1 | `references/downloads/yzhang-gh-vscode-markdown` |
| Path Intellisense | vscode-marketplace | MIT (from LICENSE in tree) | 1.0 | `references/downloads/ChristianKohler-PathIntellisense` |
| YAML (VS Code) | vscode-marketplace | MIT (from LICENSE in tree) | 1.0 | `references/downloads/redhat-developer-vscode-yaml` |
| Ruff (VS Code) | vscode-marketplace | MIT (from LICENSE in tree) | 0.9 | `references/downloads/astral-sh-ruff-vscode` |
| public-apis (directory) | data-api-directory | MIT (from LICENSE in tree) | 0.9 | `references/downloads/public-apis-public-apis` |
| markdownlint | vscode-marketplace | MIT (from LICENSE in tree) | 0.8 | `references/downloads/DavidAnson-vscode-markdownlint` |
| Error Lens | vscode-marketplace | MIT (from LICENSE in tree) | 0.7 | `references/downloads/usernamehw-vscode-error-lens` |
| EditorConfig for VS Code | vscode-marketplace | MIT (from LICENSE.md in tree) | 0.5 | `references/downloads/editorconfig-editorconfig-vscode` |
| awesome-chrome (directory) | chrome-web-store | CC0-1.0 (from LICENSE in tree) | 0.3 | `references/downloads/xyNNN-awesome-chrome` |
| Code Runner | vscode-marketplace | MIT (from LICENSE in tree) | 0.3 | `references/downloads/formulahendry-vscode-code-runner` |
| JSON Formatter | chrome-web-store | BSD (from LICENSE in tree) | 0.3 | `references/downloads/callumlocke-json-formatter` |
| Gutendex API | data-api-directory | MIT (from license in tree) | 0.1 | `references/downloads/garethbjohnson-gutendex` |
| Requestly | chrome-web-store | AGPL (study-only) (from LICENSE in tree) | 0.1 | `references/downloads/requestly-requestly` |
| best-chrome-extensions (directory) | chrome-web-store | MIT (from LICENSE in tree) | 0.1 | `references/downloads/themeselection-best-chrome-extensions` |
| awesome-browser-extensions (directory) | chrome-web-store | CC0-1.0 (from LICENSE in tree) | 0.1 | `references/downloads/rxliuli-awesome-browser-extensions` |

## Top catalog-only picks (blocker in manifest)

- Kaggle quant: Jane Street, Optiver volatility, G-Research crypto, Home Credit, IEEE fraud (account+rules).
- Kaggle models: Qwen3/Qwen2.5-Coder, Gemma 3, Llama 3.1/3.2, DeepSeek R1 (weights+license+GPU).
- No-key APIs: Open-Meteo, Nominatim, USGS earthquakes, Frankfurter, Nager.Date, Open Library, The Met-style open data via Socrata/Data.gov/Wikidata.
- Key APIs worth registering: FRED, SEC EDGAR, Alpha Vantage, Finnhub, Polygon, Twelve Data, CoinGecko, OpenRouter/Groq (keys).
- VS Code closed-but-essential: Pylance, C/C++, Remote-SSH, Dev Containers, Live Share, Copilot Chat (plan).
- Chrome closed-but-notable: Grammarly, Claude in Chrome (paid plan), 1Password, Todoist, Loom, OneTab, Tampermonkey.
