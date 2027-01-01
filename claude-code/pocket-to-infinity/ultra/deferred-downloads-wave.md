# Deferred downloads wave (T-014) — quarantined only

Downloaded 2026-12-30 CST under Dà standing approve-all. Queue: deferred 17
from `ultra/new-horizons-wave2.md` + honorable mentions from
`ultra/new-horizons-wave1.md`. Shallow clones (`--depth 1 --no-tags
--single-branch`, LFS smudge skipped) to
`references/installed/frontier/<owner>-<repo>/`. **Nothing executed/
installed/imported.** License from each repo LICENSE file; copyleft/
source-available/commercial = study-only. Static vet counts are regex
hits, not findings.

Sizing: unauthenticated GitHub API was rate-limited (403, shared IP), so
no API sizes; actual shallow bytes measured per clone, sequential-then-
4-parallel with 42GiB disk floor (guardrail review 40G) and 8GiB wave cap
target. Final scanned total **9.21 GB** (cap exceeded by retry of
data-heavy tau2-bench 1,099MB + terminal-bench 298MB after partial-stub
cleanup; disk guardrail never approached — free 50.6GiB at start,
68.6GiB at report after external cleanup by parallel lanes).
Huge/GPU items all fit shallow: ray 575.5MB, unsloth 384.8MB,
airflow 334.2MB, sglang 293.2MB, kilocode 188.1MB, deno 132.9MB,
lerobot 31.7MB (LFS datasets skipped), LlamaFactory 20.1MB.

## Result

- **51/52 downloaded quarantined**: deferred 17/17 + honorable 34/35.
- Deferred: Infisical/infisical only — clone index-pack exceeded ~15min
  under shared CPU (partial ~595MB on disk when stopped, removed);
  exact shallow size not measured. Next-wave retry alone.
- Study-only 11: skyvern AGPL, typesense GPL, weaviate enterprise parts,
  unsloth AGPL+Apache, sops MPL, OmniParser CC-BY, trufflehog AGPL,
  FalkorDB SSPL+AGPL, windmill Apache+AGPL, screenpipe commercial,
  bun per-file verify.
- Registry: single-writer, backup
  `ultra/catalog-pre-deferred-downloads-backup.sqlite`, BEGIN IMMEDIATE,
  max idx re-checked inside txn. Parallel lanes had moved records
  9,464 -> 11,936 before registration, so this wave registered
  **idx 11937-11987**, records **11,936 -> 11,987**. Existing rows
  untouched (invocable_now rows 1,214 before and after; Lane 1 flips
  preserved). Dedupe by URL+name: 0 duplicates.
- Verified `pocket.py invoke 11950` (sglang) exit 0, quarantined/
  not runnable; search returns idx 11950.
- Manifest `ultra/deferred-downloads-wave-manifest.json`; scripts
  `ultra/deferred_downloads_wave.py`, `ultra/register_deferred_downloads.py`;
  log `ultra/deferred-downloads-wave.log`. Runtime restart mid-wave
  killed 8 in-flight clones (network errors); resumed from manifest
  checkpoint, all completed on retry.

## Deferred 17

| idx | Repo | License (LICENSE file) | Study-only | Size MB | Head | Vet shell/eval/net/cred |
|---|---|---|---|---|---|---|
| 11937 | google-deepmind/open_spiel | Apache-2.0 (from LICENSE file) | no | 59.9 | `4956843d7375` | 43/63/20/133 |
| 11938 | falcosecurity/falco | Apache-2.0 (from LICENSE file) | no | 16.8 | `7b0da58d853c` | 9/0/0/22 |
| 11939 | Skyvern-AI/skyvern | AGPL-3.0 (from LICENSE file) | YES | 198.8 | `98fbf1672683` | 158/81/88/292 |
| 11940 | typesense/typesense | GPL-3.0 (from LICENSE file) | YES | 15.5 | `107fca906854` | 11/3/6/80 |
| 11941 | biomejs/biome | Apache-2.0 + MIT (from LICENSE file) | no | 226.9 | `9a64530bf448` | 24/198/90/228 |
| 11942 | chroma-core/chroma | Apache-2.0 (from LICENSE file) | no | 71.4 | `de23e66316ca` | 26/65/33/359 |
| 11943 | weaviate/weaviate | BSD-3-Clause + enterprise (from LICENSE file) | YES | 80.2 | `b594da573f03` | 6/0/37/13 |
| 11944 | debezium/debezium | MIT + Apache-2.0 (from LICENSE file) | no | 64.7 | `bf7718a82ff2` | 7/52/8/36 |
| 11945 | Kilo-Org/kilocode | MIT (from LICENSE file) | no | 188.1 | `5dca0216ad01` | 242/302/425/2781 |
| 11946 | tailscale/tailscale | BSD-3-Clause (from LICENSE file) | no | 34.5 | `b3c6c8175794` | 2/4/20/7 |
| 11947 | unslothai/unsloth | AGPL-3.0 + Apache-2.0 (from LICENSE file) | YES | 384.8 | `c1c5a7bcea5f` | 3086/3487/1462/11057 |
| 11948 | hiyouga/LlamaFactory | Apache-2.0 (from LICENSE file) | no | 20.1 | `6f0ec85c4aca` | 6/9/6/180 |
| 11949 | huggingface/lerobot | Apache-2.0 (from LICENSE file) | no | 31.7 | `bba596a450a1` | 46/259/16/112 |
| 11950 | sgl-project/sglang | Apache-2.0 (from LICENSE file) | no | 293.2 | `576445ce0425` | 507/766/1239/2932 |
| 11951 | denoland/deno | MIT (from LICENSE file) | no | 132.9 | `c47fc1c0d453` | 234/200/141/92 |
| 11952 | ray-project/ray | Apache-2.0 (from LICENSE file) | no | 575.5 | `81b15752d806` | 462/407/555/3015 |
| 11953 | apache/airflow | Apache-2.0 (from LICENSE file) | no | 334.2 | `337a7835498b` | 750/69/416/2871 |

## Honorable mentions (34)

| idx | Repo | License (LICENSE file) | Study-only | Size MB | Head | Vet shell/eval/net/cred |
|---|---|---|---|---|---|---|
| 11954 | SWE-agent/mini-swe-agent | MIT (from LICENSE file) | no | 2.4 | `eea7bc9f9c5e` | 34/1/13/98 |
| 11955 | blazickjp/arxiv-mcp-server | Apache-2.0 (from LICENSE file) | no | 2.3 | `083592bd846e` | 5/0/26/44 |
| 11956 | stefan-jansen/zipline-reloaded | Apache-2.0 (from LICENSE file) | no | 27.4 | `df717680c1c6` | 2/7/7/40 |
| 11957 | openai/mle-bench | MIT (from LICENSE file) | no | 3.0 | `3f3a50b15ed3` | 2/0/1/9 |
| 11958 | sierra-research/tau2-bench | MIT (from LICENSE file) | no | 1099.2 | `9daa383b5fe5` | 26/7/18/148 |
| 11959 | laude-institute/terminal-bench | Apache-2.0 (from LICENSE file) | no | 298.3 | `d28711d0da26` | 372/39/85/147 |
| 11960 | FiloSottile/age | BSD-3-Clause (from LICENSE file, hand-verified) | no | 1.1 | `27282b6f4fee` | 0/0/0/0 |
| 11961 | getsops/sops | MPL-2.0 (from LICENSE file) | YES | 1.7 | `e2b7de21d113` | 0/0/0/6 |
| 11962 | stripe/agent-toolkit | MIT (from LICENSE file) | no | 4.0 | `335fe82ee803` | 4/0/0/0 |
| 11963 | docker/mcp-gateway | MIT (from LICENSE file) | no | 361.6 | `4b5180c5ba8e` | 0/298/24/55 |
| 11964 | ibis-project/ibis | Apache-2.0 (from LICENSE file) | no | 167.6 | `8de89ca7f1e3` | 15/18/20/212 |
| 11965 | malloydata/malloy | MIT (from LICENSE file) | no | 79.3 | `f57c967d8c7f` | 17/17/10/117 |
| 11966 | pipecat-ai/pipecat | BSD-2-Clause (from LICENSE file) | no | 86.5 | `7d96b511273d` | 27/27/27/1997 |
| 11967 | livekit/agents | Apache-2.0 (from LICENSE file) | no | 29.7 | `3d54649b517c` | 21/7/24/560 |
| 11968 | microsoft/OmniParser | CC-BY-4.0 (from LICENSE file) | YES | 41.5 | `a25511420c07` | 1/1/7/12 |
| 11969 | simular-ai/Agent-S | Apache-2.0 (from LICENSE file) | no | 21.2 | `dbd44b4b9ad7` | 108/48/40/281 |
| 11970 | kuzudb/kuzu | MIT (from LICENSE file) | no | 544.9 | `89f0263cc7a1` | 35/17/14/72 |
| 11971 | unitycatalog/unitycatalog | Apache-2.0 (from LICENSE file) | no | 63.5 | `e22589ac6e79` | 55/37/20/110 |
| 11972 | Eventual-Inc/Daft | Apache-2.0 (from LICENSE file) | no | 39.3 | `865feff8cc47` | 39/22/31/182 |
| 11973 | awslabs/mcp | Apache-2.0 (from LICENSE file) | no | 97.5 | `fc501f60204c` | 252/9/113/1406 |
| 11974 | cilium/tetragon | Apache-2.0 (from LICENSE file) | no | 234.6 | `11f38283acd2` | 0/25/42/21 |
| 11975 | trufflesecurity/trufflehog | AGPL-3.0 (from LICENSE file) | YES | 31.4 | `de08ba546b29` | 0/0/0/13 |
| 11976 | FalkorDB/FalkorDB | SSPL-1.0 + AGPL-3.0 (from LICENSE file) | YES | 37.7 | `2f38812ad93b` | 138/114/41/149 |
| 11977 | ad-freiburg/qlever | Apache-2.0 (from LICENSE file) | no | 215.7 | `868dcb43ea71` | 0/0/9/4 |
| 11978 | windmill-labs/windmill | Apache-2.0 + AGPL-3.0 (from LICENSE file) | YES | 170.7 | `510902b6b2b3` | 121/103/173/578 |
| 11979 | mediar-ai/screenpipe | Screenpipe Commercial License (from LICENSE file) | YES | 438.5 | `f3f093a48af4` | 705/129/232/846 |
| 11980 | microsoft/EconML | BSD-3-Clause (from LICENSE file) | no | 78.0 | `0a42032ece0e` | 0/2/2/5 |
| 11981 | Physical-Intelligence/openpi | Apache-2.0 (from LICENSE file) | no | 2.1 | `215abfb217db` | 1/2/6/12 |
| 11982 | Z3Prover/z3 | MIT (from LICENSE file) | no | 83.5 | `1be8fa3c9531` | 162/612/11/1302 |
| 11983 | leanprover/lean4 | Apache-2.0 (from LICENSE file) | no | 873.5 | `67213c780187` | 36/0/7/126 |
| 11984 | keycloak/keycloak | Apache-2.0 (from LICENSE file) | no | 184.2 | `8cee8107bfd0` | 1/84/250/82 |
| 11985 | oven-sh/bun | BSD-3-Clause core (from LICENSE file; per-file verify) | YES | 617.2 | `eb0b80c9f702` | 3044/4162/4118/5820 |
| 11986 | envoyproxy/envoy | Apache-2.0 (from LICENSE file) | no | 244.5 | `e6db276bd8cd` | 16/6/21/66 |
| 11987 | apache/spark | Apache-2.0 (from LICENSE file) | no | 300.6 | `2355e0bce2fd` | 62/506/16/734 |

## Next queue

Infisical retry solo; activation candidates small/clean first
(mini-swe-agent, arxiv-mcp-server, age, zipline-reloaded, ibis,
open_spiel, falco defensive) with per-item vet — kilocode/sglang/
unsloth skills/hooks prompt-injection vet, GPU decision before any
sglang/unsloth/LlamaFactory/lerobot activation, copyleft study-only
never embedded without license review. evilginx2 never; mlfinlab blocked.
