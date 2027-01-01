# Discovery broadening — PyPI / npm / crates.io packages (2026-12-30)

**FINAL (main + supplement): scouted 6,577 raw hits → 3,550 unique relevant → 260 registry dupes → 3,290 new before cap → manifest 910 entries (npm 400 / PyPI 309 / crates 201; devtools 444, data 164, media 97, agents 91, quant 63, mcp 51) → downloaded quarantined 116 (npm 41 / crates 39 / PyPI 36), 480,127,988 bytes = 0.480 GB unpacked. Registry untouched by this task (read-only; count moved 11,936 → 11,987 concurrently by others).**


Registry READ-ONLY (parent registers). Downloaded source is quarantined under `references/downloads/packages-discovery-20261230/<ecosystem>/`, unpacked with a path-traversal/symlink-safe extractor, **not executed, imported, installed, or built**. Copyleft/source-available and unknown-license items are flagged study-only in the manifest blocker.

## Counts

- Scouted raw hits: **6577** (PyPI top-by-downloads 2500, npm search 2077, crates 2000)
- Unique relevant candidates (category-classified, thresholds met): **3550**
- Duplicates vs registry (11,936 records + invoke_registry + activated/): **260**
- New before cap: **3290** (pypi 801, npm 1304, crates 1185)
- Manifest entries (capped per ecosystem {'pypi': 300, 'npm': 300, 'crates': 180}): **780** — by ecosystem {'crates': 180, 'npm': 300, 'pypi': 300}, by category {'devtools': 444, 'media': 97, 'data': 164, 'mcp': 11, 'agents': 61, 'quant': 3}
- Downloaded quarantined: **90** — by ecosystem {'pypi': 30, 'npm': 30, 'crates': 30}, by category {'quant': 3, 'agents': 13, 'media': 22, 'data': 21, 'devtools': 22, 'mcp': 9}
- Downloaded size (unpacked on disk): **410621673 bytes = 0.411 GB** (archive bytes fetched: 86713630)
- Disk free at start: 69G (parent-supplied); archive cap 25MB/package, target 30/ecosystem, category round-robin for diversity.

## Method / APIs (keyless)

- PyPI: ecosyste.ms `registries/pypi.org/packages?sort=downloads` pages 1–25 (top 2,500 by last-month downloads), classified by name/description/keywords. PyPI's own search page returned a bot challenge and was not bypassed; download uses official `pypi.org/pypi/<name>/json` sdist (wheel only if no sdist, noted in blocker).
- npm: `registry.npmjs.org/-/v1/search` keyword queries per category (size=100, popularity-weighted), monthly downloads ≥5k, relevance-token or publisher-keyword match; tarball from registry metadata.
- crates.io: `/api/v1/crates` keyword/category queries sorted by recent-downloads plus relevance `q` queries, recent (90d) downloads ≥2k; license/version/crate_size from `/crates/<name>`, `.crate` from dl_path. Polite sequential pacing.
- Dedupe: normalized exact name, unscoped name segment, GitHub owner/repo pair, and package URL vs `records` + `invoke_registry` + `activated/` dir names. Scoped npm names dedupe on full scope/name + repo, not bare segment (avoids false dups like `sdk`).
- Popularity periods differ by ecosystem and are labeled per-entry in the manifest; do not compare raw numbers across ecosystems.
- Relevance is token-based; some devtools/data entries are foundational libraries (SDKs, HTTP, DB) rather than niche tools. Parent should sanity-check category before registering.

## Duplicate breakdown

- crates: registry exact name × 8
- crates: registry github repo × 59
- crates: registry name segment × 9
- npm: registry exact name × 15
- npm: registry github repo × 64
- npm: registry name segment × 7
- pypi: registry exact name × 36
- pypi: registry github repo × 41
- pypi: registry name segment × 21

## Downloaded batch

| ecosystem | name | version | category | popularity | license | unpacked MB | sha256 (archive) | path |
|---|---|---|---|---|---|---|---|---|
| crates | syn | 3.0.12 | devtools | 1,234,245,233 | MIT OR Apache-2.0 | 2.37 | b72eeaa69e2cd640 | `references/downloads/packages-discovery-20261230/crates/syn-3.0.12` |
| crates | quote | 1.0.47 | devtools | 647,043,320 | MIT OR Apache-2.0 | 0.14 | 1fbf4db142a473a8 | `references/downloads/packages-discovery-20261230/crates/quote-1.0.47` |
| crates | proc-macro2 | 1.0.113 | devtools | 641,215,915 | MIT OR Apache-2.0 | 0.28 | 00f528c9ee4b908f | `references/downloads/packages-discovery-20261230/crates/proc-macro2-1.0.113` |
| crates | unicode-ident | 1.0.27 | devtools | 634,901,059 | (MIT OR Apache-2.0) AND Unicode-3.0 | 0.34 | a2c754d6c33795a1 | `references/downloads/packages-discovery-20261230/crates/unicode-ident-1.0.27` |
| crates | cc | 1.16.0 | devtools | 533,867,167 | MIT OR Apache-2.0 | 0.64 | 7739e4728d64ba8d | `references/downloads/packages-discovery-20261230/crates/cc-1.16.0` |
| crates | log | 0.4.35 | devtools | 530,750,704 | MIT OR Apache-2.0 | 0.25 | 5d15f86d12da44cd | `references/downloads/packages-discovery-20261230/crates/log-0.4.35` |
| crates | autocfg | 1.5.2 | devtools | 499,089,188 | Apache-2.0 OR MIT | 0.06 | 107d767ae7f210ff | `references/downloads/packages-discovery-20261230/crates/autocfg-1.5.2` |
| crates | find-msvc-tools | 0.1.18 | devtools | 462,008,109 | MIT OR Apache-2.0 | 0.12 | 4bdf85a5bc8b49a7 | `references/downloads/packages-discovery-20261230/crates/find-msvc-tools-0.1.18` |
| crates | rustversion | 1.0.23 | devtools | 390,836,388 | MIT OR Apache-2.0 | 0.08 | cf54715a573b99ac | `references/downloads/packages-discovery-20261230/crates/rustversion-1.0.23` |
| crates | png | 0.18.1 | media | 168,966,912 | MIT OR Apache-2.0 | 0.57 | 60769b8b31b2a9f2 | `references/downloads/packages-discovery-20261230/crates/png-0.18.1` |
| crates | image | 0.25.10 | media | 119,146,632 | MIT OR Apache-2.0 | 1.41 | 85ab80394333c02f | `references/downloads/packages-discovery-20261230/crates/image-0.25.10` |
| crates | zune-core | 0.5.6 | media | 108,181,358 | MIT OR Apache-2.0 OR Zlib | 0.13 | 7a0c9618cb48dd63 | `references/downloads/packages-discovery-20261230/crates/zune-core-0.5.6` |
| crates | zune-jpeg | 0.5.19 | media | 106,857,280 | MIT OR Apache-2.0 OR Zlib | 1.12 | e39092388c778273 | `references/downloads/packages-discovery-20261230/crates/zune-jpeg-0.5.19` |
| crates | ucd-trie | 0.1.8 | data | 106,155,936 | MIT OR Apache-2.0 | 0.17 | 8f20bdbfc9915686 | `references/downloads/packages-discovery-20261230/crates/ucd-trie-0.1.8` |
| crates | moxcms | 0.9.3 | media | 105,274,628 | BSD-3-Clause OR Apache-2.0 | 1.78 | 4f3bde630df94eff | `references/downloads/packages-discovery-20261230/crates/moxcms-0.9.3` |
| crates | rusqlite | 0.44.0 | data | 97,157,609 | MIT | 0.86 | 18c59678a9392184 | `references/downloads/packages-discovery-20261230/crates/rusqlite-0.44.0` |
| crates | color_quant | 2.0.0 | media | 75,013,580 | MIT | 0.03 | 00c1c79b421ca69d | `references/downloads/packages-discovery-20261230/crates/color_quant-2.0.0` |
| crates | image-webp | 0.2.5 | media | 74,884,022 | MIT OR Apache-2.0 | 0.39 | 7c8d2831f3eb9706 | `references/downloads/packages-discovery-20261230/crates/image-webp-0.2.5` |
| crates | tiff | 0.11.3 | media | 71,974,580 | MIT | 0.48 | b63feaf3343d35b6 | `references/downloads/packages-discovery-20261230/crates/tiff-0.11.3` |
| crates | deadpool | 0.13.1 | data | 67,662,652 | MIT OR Apache-2.0 | 0.18 | 3e98a7e119cd347f | `references/downloads/packages-discovery-20261230/crates/deadpool-0.13.1` |
| crates | deadpool-runtime | 0.3.1 | data | 65,116,012 | MIT OR Apache-2.0 | 0.04 | 2657f61fb1dd8bf3 | `references/downloads/packages-discovery-20261230/crates/deadpool-runtime-0.3.1` |
| crates | rgb | 0.8.53 | media | 57,695,689 | MIT | 0.09 | 47b34b781b31e5d7 | `references/downloads/packages-discovery-20261230/crates/rgb-0.8.53` |
| crates | rmcp | 3.17.1 | mcp | 42,839,688 | Apache-2.0 | 4.84 | 1926ae6175835d29 | `references/downloads/packages-discovery-20261230/crates/rmcp-3.17.1` |
| crates | postgres-types | 0.2.15 | data | 41,477,931 | MIT OR Apache-2.0 | 0.21 | 3902ad2ac8331c9d | `references/downloads/packages-discovery-20261230/crates/postgres-types-0.2.15` |
| crates | arboard | 3.7.0 | media | 41,208,568 | MIT OR Apache-2.0 | 0.19 | aeb9553e62312c87 | `references/downloads/packages-discovery-20261230/crates/arboard-3.7.0` |
| crates | tokio-postgres | 0.7.19 | data | 39,104,435 | MIT OR Apache-2.0 | 0.49 | fe2abe36f278f336 | `references/downloads/packages-discovery-20261230/crates/tokio-postgres-0.7.19` |
| crates | rmcp-macros | 3.17.1 | mcp | 21,979,472 | Apache-2.0 | 0.11 | d8e03f27f6bbaefe | `references/downloads/packages-discovery-20261230/crates/rmcp-macros-3.17.1` |
| crates | sqlite-wasm-rs | 0.7.1 | data | 21,077,198 | MIT | 11.13 | 96a699020b511fe0 | `references/downloads/packages-discovery-20261230/crates/sqlite-wasm-rs-0.7.1` |
| crates | rsqlite-vfs | 0.2.0 | data | 20,894,239 | MIT | 0.18 | 353b74f9810d5b08 | `references/downloads/packages-discovery-20261230/crates/rsqlite-vfs-0.2.0` |
| crates | diesel | 2.4.1 | data | 15,362,330 | MIT OR Apache-2.0 | 3.64 | 1ac315e5813dd853 | `references/downloads/packages-discovery-20261230/crates/diesel-2.4.1` |
| npm | ansi-styles | 7.0.0 | devtools | 4,183,720,551 | MIT | 0.02 | 5583a0ce8a1377d2 | `references/downloads/packages-discovery-20261230/npm/ansi-styles-7.0.0` |
| npm | commander | 15.1.0 | devtools | 3,470,462,471 | MIT | 0.21 | 308f16a324f6d0c8 | `references/downloads/packages-discovery-20261230/npm/commander-15.1.0` |
| npm | string-width | 9.0.0 | devtools | 3,266,018,834 | MIT | 0.02 | 68124e1a131ee0af | `references/downloads/packages-discovery-20261230/npm/string-width-9.0.0` |
| npm | ansi-regex | 6.6.0 | devtools | 3,055,243,919 | MIT | 0.01 | dfb386fd02161f96 | `references/downloads/packages-discovery-20261230/npm/ansi-regex-6.6.0` |
| npm | chalk | 6.0.1 | devtools | 2,894,763,895 | MIT | 0.06 | 22a5b05d62a304c9 | `references/downloads/packages-discovery-20261230/npm/chalk-6.0.1` |
| npm | wrap-ansi | 11.0.0 | devtools | 2,690,656,334 | MIT | 0.03 | 5566b73c78333955 | `references/downloads/packages-discovery-20261230/npm/wrap-ansi-11.0.0` |
| npm | mime-db | 1.54.0 | data | 2,007,074,391 | MIT | 0.23 | 2b21054e65d0eabd | `references/downloads/packages-discovery-20261230/npm/mime-db-1.54.0` |
| npm | pg | 8.23.1 | data | 491,503,241 | MIT | 0.10 | 0d7999c755c25f7c | `references/downloads/packages-discovery-20261230/npm/pg-8.23.1` |
| npm | pg-pool | 3.14.0 | data | 463,917,396 | MIT | 0.03 | 0b0b8729c09d5eaa | `references/downloads/packages-discovery-20261230/npm/pg-pool-3.14.0` |
| npm | file-type | 22.4.0 | media | 346,203,004 | MIT | 0.14 | a7a44b2db849bf9e | `references/downloads/packages-discovery-20261230/npm/file-type-22.4.0` |
| npm | drizzle-orm | 0.45.4 | data | 234,920,240 | Apache-2.0 | 10.52 | 9d28e78c15fbd781 | `references/downloads/packages-discovery-20261230/npm/drizzle-orm-0.45.4` |
| npm | drizzle-kit | 0.31.11 | data | 195,065,736 | MIT | 10.27 | 27689d72b4fa8a77 | `references/downloads/packages-discovery-20261230/npm/drizzle-kit-0.31.11` |
| npm | systeminformation | 6.7.1 | media | 135,275,331 | MIT | 1.36 | 64db3a58ba8e374e | `references/downloads/packages-discovery-20261230/npm/systeminformation-6.7.1` |
| npm | @opentelemetry/instrumentation-openai | 0.25.0 | agents | 52,648,992 | Apache-2.0 | 0.30 | 9074e90c90ab2285 | `references/downloads/packages-discovery-20261230/npm/opentelemetry-instrumentation-openai-0.25.0` |
| npm | am-i-vibing | 0.5.0 | agents | 44,407,231 | MIT | 0.06 | 04355987537ac857 | `references/downloads/packages-discovery-20261230/npm/am-i-vibing-0.5.0` |
| npm | mediabunny | 1.66.8 | media | 39,834,090 | MPL-2.0 | 12.04 | 250b5175d647f969 | `references/downloads/packages-discovery-20261230/npm/mediabunny-1.66.8` |
| npm | @langchain/core | 1.5.7 | agents | 37,901,729 | MIT | 8.07 | e097299e9f7346a5 | `references/downloads/packages-discovery-20261230/npm/langchain-core-1.5.7` |
| npm | @langchain/openai | 1.9.1 | agents | 23,402,345 | MIT | 2.28 | 68d3bef4f5d244ec | `references/downloads/packages-discovery-20261230/npm/langchain-openai-1.9.1` |
| npm | @storybook/addon-mcp | 11.1.2 | mcp | 17,552,473 | MIT | 0.08 | 00f1761123b2027b | `references/downloads/packages-discovery-20261230/npm/storybook-addon-mcp-11.1.2` |
| npm | @assistant-ui/react | 0.16.1 | mcp | 16,522,731 | MIT | 3.06 | 61f729928b5d02e0 | `references/downloads/packages-discovery-20261230/npm/assistant-ui-react-0.16.1` |
| npm | react-player | 3.4.0 | media | 14,237,412 | MIT | 0.04 | eba0fe403030a8a8 | `references/downloads/packages-discovery-20261230/npm/react-player-3.4.0` |
| npm | fallow | 4.1.0 | mcp | 13,538,687 | MIT | 3.13 | c9d566e1da1fb47d | `references/downloads/packages-discovery-20261230/npm/fallow-4.1.0` |
| npm | music-metadata | 13.11.0 | media | 13,381,373 | MIT | 1.58 | 9dbb5a852b0d3231 | `references/downloads/packages-discovery-20261230/npm/music-metadata-13.11.0` |
| npm | @storybook/mcp | 11.1.2 | mcp | 12,471,829 | MIT | 0.17 | 01ca13efd8c26d38 | `references/downloads/packages-discovery-20261230/npm/storybook-mcp-11.1.2` |
| npm | mcp-remote | 0.21.1 | mcp | 11,183,448 | MIT | 2.46 | e13fa457876399a5 | `references/downloads/packages-discovery-20261230/npm/mcp-remote-0.21.1` |
| npm | @promptbook/utils | 0.114.0-50 | agents | 9,850,044 | CC-BY-4.0 | 4.23 | f366d58476ab7c3a | `references/downloads/packages-discovery-20261230/npm/promptbook-utils-0.114.0-50` |
| npm | @langchain/anthropic | 1.6.12 | agents | 9,804,472 | MIT | 1.16 | 43be68f1bd50ee26 | `references/downloads/packages-discovery-20261230/npm/langchain-anthropic-1.6.12` |
| npm | @better-auth/mcp | 1.7.32 | mcp | 9,719,860 | MIT | 0.02 | 4b76b1aa8e9c099d | `references/downloads/packages-discovery-20261230/npm/better-auth-mcp-1.7.32` |
| npm | mcp-handler | 2.6.0 | mcp | 8,816,390 | Apache-2.0 | 0.43 | be4045d98e170dce | `references/downloads/packages-discovery-20261230/npm/mcp-handler-2.6.0` |
| npm | @deepgram/captions | 1.2.0 | media | 3,090,871 | MIT | 0.09 | 357f529770f05674 | `references/downloads/packages-discovery-20261230/npm/deepgram-captions-1.2.0` |
| pypi | boto3 | 1.45.10 | devtools | 2,380,907,918 | Apache-2.0 | 1.01 | 0c9260b2338b9999 | `references/downloads/packages-discovery-20261230/pypi/boto3-1.45.10` |
| pypi | click | 8.5.1 | devtools | 1,201,013,343 | BSD-3-Clause | 1.51 | 9bbfada76703fd1d | `references/downloads/packages-discovery-20261230/pypi/click-8.5.1` |
| pypi | pytest | 9.2.0 | devtools | 1,071,075,310 | MIT | 7.56 | 97c4f3b1f3c7414a | `references/downloads/packages-discovery-20261230/pypi/pytest-9.2.0` |
| pypi | httpx | 0.29.0 | devtools | 978,362,916 | BSD-3-Clause | 0.85 | 700928ee6c1f4213 | `references/downloads/packages-discovery-20261230/pypi/httpx-0.29.0` |
| pypi | botocore | 1.45.10 | data | 937,613,810 | Apache-2.0 | 148.50 | 1e7842e370a9a7fa | `references/downloads/packages-discovery-20261230/pypi/botocore-1.45.10` |
| pypi | httpcore | 1.0.9 | devtools | 916,326,683 | BSD-3-Clause | 0.50 | 6e34463af53fd2ab | `references/downloads/packages-discovery-20261230/pypi/httpcore-1.0.9` |
| pypi | rpds-py | 2026.12.2 | data | 802,177,221 | MIT | 0.31 | 25ef24f80492d603 | `references/downloads/packages-discovery-20261230/pypi/rpds-py-2026.12.2` |
| pypi | tzdata | 2026.6 | data | 801,697,095 | Apache-2.0 | 0.62 | 85d2cd9c09f81f0b | `references/downloads/packages-discovery-20261230/pypi/tzdata-2026.6` |
| pypi | jsonschema | 4.26.0 | data | 786,415,758 | MIT | 3.22 | 0c26707e2efad8aa | `references/downloads/packages-discovery-20261230/pypi/jsonschema-4.26.0` |
| pypi | jsonschema-specifications | 2025.9.1 | data | 763,815,066 | MIT | 0.12 | b540987f239e7456 | `references/downloads/packages-discovery-20261230/pypi/jsonschema-specifications-2025.9.1` |
| pypi | platformdirs | 4.16.0 | data | 756,586,521 | MIT | 0.51 | 95b650a05a7ff99a | `references/downloads/packages-discovery-20261230/pypi/platformdirs-4.16.0` |
| pypi | pandas | 3.1.2 | data | 754,252,190 | BSD-3-Clause | 30.41 | 66c6613dbc2b5e47 | `references/downloads/packages-discovery-20261230/pypi/pandas-3.1.2` |
| pypi | aiohttp | 3.14.5 | devtools | 595,033,530 | Apache-2.0 AND MIT | 17.46 | 5558a7f5a05af9ec | `references/downloads/packages-discovery-20261230/pypi/aiohttp-3.14.5` |
| pypi | google-auth | 2.63.7 | devtools | 448,663,710 | Apache 2.0 | 2.76 | 98b2b03bdd951e64 | `references/downloads/packages-discovery-20261230/pypi/google-auth-2.63.7` |
| pypi | psutil | 7.2.2 | agents | 434,951,531 | BSD-3-Clause | 2.17 | 0746f5f8d406af34 | `references/downloads/packages-discovery-20261230/pypi/psutil-7.2.2` |
| pypi | pypdf | 7.4.2 | media | 285,117,016 | BSD-3-Clause | 19.04 | f1051628b0743fbb | `references/downloads/packages-discovery-20261230/pypi/pypdf-7.4.2` |
| pypi | tiktoken | 0.14.0 | agents | 253,911,661 | MIT License
        
        Copyright (c) 2022 OpenAI, Shantanu Jain
        
        Permission is hereby granted, free of charge, to any person obtaining a copy
        of this software and associated documentation files (the "Software"), to deal
        in the Software without restriction, including without limitation the rights
        to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
        copies of the Software, and to permit persons to whom the Software is
        furnished to do so, subject to the following conditions:
        
        The above copyright notice and this permission notice shall be included in all
        copies or substantial portions of the Software.
        
        THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
        IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
        FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
        AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
        LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
        OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
        SOFTWARE. | 0.14 | 231dec90efcdccf1 | `references/downloads/packages-discovery-20261230/pypi/tiktoken-0.14.0` |
| pypi | prompt_toolkit | 3.0.53 | agents | 234,143,555 | BSD License | 1.83 | 9ec8a0ad96d5c561 | `references/downloads/packages-discovery-20261230/pypi/prompt_toolkit-3.0.53` |
| pypi | anthropic | 2.25.0 | agents | 224,637,002 | Apache-2.0 | 18.35 | 9e0c638dd9a94676 | `references/downloads/packages-discovery-20261230/pypi/anthropic-2.25.0` |
| pypi | pypdfium2 | 5.16.1 | media | 169,907,814 | BSD-3-Clause, Apache-2.0, dependency licenses | 1.98 | d0fb82bc5746fffd | `references/downloads/packages-discovery-20261230/pypi/pypdfium2-5.16.1` |
| pypi | ipython | 9.19.1 | agents | 125,035,609 | BSD-3-Clause | 7.56 | 8d717edbe293adcb | `references/downloads/packages-discovery-20261230/pypi/ipython-9.19.1` |
| pypi | slack-sdk | 3.53.0 | agents | 97,399,427 | MIT | 2.13 | ff29e1276e021bf2 | `references/downloads/packages-discovery-20261230/pypi/slack-sdk-3.53.0` |
| pypi | pdfminer.six | 20260107 | media | 84,406,424 | MIT | 16.59 | 96bfd431e3577a55 | `references/downloads/packages-discovery-20261230/pypi/pdfminer.six-20260107` |
| pypi | pycryptodome | 4.8.1 | quant | 83,512,446 | BSD-2-Clause AND Unlicense AND MIT | 7.46 | 693d42605003de16 | `references/downloads/packages-discovery-20261230/pypi/pycryptodome-4.8.1` |
| pypi | langchain-protocol | 0.0.22 | agents | 71,414,011 | MIT | 0.03 | 61267bc9f478c9df | `references/downloads/packages-discovery-20261230/pypi/langchain-protocol-0.0.22` |
| pypi | vine | 5.1.0 | quant | 53,587,495 | BSD | 0.10 | 8b62e981d35c4104 | `references/downloads/packages-discovery-20261230/pypi/vine-5.1.0` |
| pypi | imageio | 2.39.0 | media | 47,425,080 | BSD-2-Clause | 1.61 | 964de3ec7f562f43 | `references/downloads/packages-discovery-20261230/pypi/imageio-2.39.0` |
| pypi | ctranslate2 | 4.9.5 | quant | 30,900,116 | MIT | 6.72 | 73e5d0593cc478b1 | `references/downloads/packages-discovery-20261230/pypi/ctranslate2-4.9.5` |
| pypi | yt-dlp | 2026.12.12 | media | 25,205,000 | Unlicense | 12.83 | 972667be758bdcec | `references/downloads/packages-discovery-20261230/pypi/yt-dlp-2026.12.12` |
| pypi | youtube-transcript-api | 1.2.6 | media | 15,934,961 | MIT | 2.23 | 5a31850bdf394ef3 | `references/downloads/packages-discovery-20261230/pypi/youtube-transcript-api-1.2.6` |

## Study-only among downloaded (copyleft / source-available / unknown license)

- npm mediabunny: MPL-2.0 — copyleft/source-available license: study-only

## Blockers / not downloaded

- crates: rank cutoff × 150
- npm: rank cutoff × 269
- npm: too large × 1
- pypi: rank cutoff × 269
- pypi: too large × 1

Manifest: `ultra/discovery-packages-manifest.json` [{name,url,ecosystem,category,description,popularity,license,downloaded_path,size_bytes,blocker}]. Script: `ultra/discovery-packages.py` (idempotent; existing quarantine dirs reused).

## Supplement — category balance (quant/mcp/agents)

Main-run popularity cap crowded out quant (3) / mcp (11). Supplement re-scouted npm+crates with a strict name+description category-token filter, deduped vs registry and the existing manifest, plus 37 API-verified curated PyPI quant/mcp/agent names via ecosyste.ms lookup (dupes dropped). Same quarantine/no-execution rules.

- Supplement pool stats: {'already_in_manifest': 49, 'dup_registry': 129, 'strict_filter_rejected': 378, 'added_quant': 60, 'added_mcp': 40, 'added_agents': 30, 'downloaded_quant': 12, 'downloaded_mcp': 8, 'downloaded_agents': 6}
- Added to manifest: **130**; supplement downloaded: **26** (69.5 MB unpacked)
- **Final manifest: 910 entries** — by ecosystem {'crates': 201, 'npm': 400, 'pypi': 309}, by category {'devtools': 444, 'media': 97, 'data': 164, 'mcp': 51, 'agents': 91, 'quant': 63}
- **Final downloaded quarantined: 116** — by category {'devtools': 22, 'media': 22, 'data': 21, 'mcp': 17, 'agents': 19, 'quant': 15}; unpacked total **480127988 bytes = 0.480 GB**

| ecosystem | name | version | category | popularity | license | unpacked MB | path |
|---|---|---|---|---|---|---|---|
| npm | agent-device | 0.22.21 | agents | 7,479,540 | MIT | 5.89 | `references/downloads/packages-discovery-20261230/npm/agent-device-0.22.21` |
| crates | agent-client-protocol-schema | 1.26.1 | agents | 4,349,250 | Apache-2.0 | 2.32 | `references/downloads/packages-discovery-20261230/crates/agent-client-protocol-schema-1.26.1` |
| crates | agent-client-protocol | 5.10.0 | agents | 3,686,081 | Apache-2.0 | 2.77 | `references/downloads/packages-discovery-20261230/crates/agent-client-protocol-5.10.0` |
| npm | @sanity-labs/oclif-plugin-skills-flag | 0.3.1 | agents | 3,492,778 | MIT | 0.03 | `references/downloads/packages-discovery-20261230/npm/sanity-labs-oclif-plugin-skills-flag-0.3.1` |
| npm | @convex-dev/agent | 0.7.14 | agents | 1,745,987 | Apache-2.0 | 9.36 | `references/downloads/packages-discovery-20261230/npm/convex-dev-agent-0.7.14` |
| pypi | haystack-ai | 3.6.0 | agents | 628,808 | Apache-2.0 | 2.80 | `references/downloads/packages-discovery-20261230/pypi/haystack-ai-3.6.0` |
| pypi | langchain-mcp-adapters | 0.3.2 | mcp | 7,708,065 | MIT | 0.21 | `references/downloads/packages-discovery-20261230/pypi/langchain-mcp-adapters-0.3.2` |
| npm | @wonderwhy-er/desktop-commander | 0.3.9 | mcp | 5,151,655 | MIT | 4.52 | `references/downloads/packages-discovery-20261230/npm/wonderwhy-er-desktop-commander-0.3.9` |
| npm | @lovable.dev/mcp-js | 3.8.0 | mcp | 3,837,284 | MIT | 1.37 | `references/downloads/packages-discovery-20261230/npm/lovable.dev-mcp-js-3.8.0` |
| npm | @langchain/mcp-adapters | 2.0.3 | mcp | 2,049,217 | MIT | 1.10 | `references/downloads/packages-discovery-20261230/npm/langchain-mcp-adapters-2.0.3` |
| npm | @tanstack/ai-mcp | 1.5.2 | mcp | 1,682,262 | MIT | 7.70 | `references/downloads/packages-discovery-20261230/npm/tanstack-ai-mcp-1.5.2` |
| crates | smg-mcp | 3.0.2 | mcp | 376,594 | Apache-2.0 | 0.57 | `references/downloads/packages-discovery-20261230/crates/smg-mcp-3.0.2` |
| crates | rust-mcp-schema | 2.1.0 | mcp | 347,435 | MIT | 3.81 | `references/downloads/packages-discovery-20261230/crates/rust-mcp-schema-2.1.0` |
| crates | rig-rmcp | 0.47.2 | mcp | 265,608 | MIT | 0.17 | `references/downloads/packages-discovery-20261230/crates/rig-rmcp-0.47.2` |
| npm | amm-strategy-backtester | 1.1.5 | quant | 3,570,839 | ISC | 0.04 | `references/downloads/packages-discovery-20261230/npm/amm-strategy-backtester-1.1.5` |
| npm | monie-utils | 1.1.1 | quant | 2,124,227 | MIT | 0.58 | `references/downloads/packages-discovery-20261230/npm/monie-utils-1.1.1` |
| npm | yahoo-finance2 | 4.1.0 | quant | 929,042 | MIT | 5.93 | `references/downloads/packages-discovery-20261230/npm/yahoo-finance2-4.1.0` |
| pypi | ib_async | 3.1.0 | quant | 832,388 | BSD-2-Clause | 1.68 | `references/downloads/packages-discovery-20261230/pypi/ib_async-3.1.0` |
| npm | indicatorts | 2.6.2 | quant | 507,966 | MIT | 0.97 | `references/downloads/packages-discovery-20261230/npm/indicatorts-2.6.2` |
| pypi | pandas-ta | 0.4.71b0 | quant | 325,707 | mit | 2.65 | `references/downloads/packages-discovery-20261230/pypi/pandas-ta-0.4.71b0` |
| crates | ibapi | 6.3.1 | quant | 193,672 | MIT | 8.19 | `references/downloads/packages-discovery-20261230/crates/ibapi-6.3.1` |
| pypi | empyrical-reloaded | 0.7.3 | quant | 193,114 | Apache-2.0 | 1.05 | `references/downloads/packages-discovery-20261230/pypi/empyrical-reloaded-0.7.3` |
| pypi | stockstats | 0.6.18 | quant | 178,461 | BSD-3-Clause | 0.68 | `references/downloads/packages-discovery-20261230/pypi/stockstats-0.6.18` |
| crates | polymarket_client_sdk_v2 | 0.10.0 | quant | 173,748 | MIT | 1.63 | `references/downloads/packages-discovery-20261230/crates/polymarket_client_sdk_v2-0.10.0` |
| crates | pricelevel | 0.10.2 | quant | 88,913 | MIT | 3.22 | `references/downloads/packages-discovery-20261230/crates/pricelevel-0.10.2` |
| crates | financial_types | 0.3.4 | quant | 76,018 | MIT | 0.27 | `references/downloads/packages-discovery-20261230/crates/financial_types-0.3.4` |
