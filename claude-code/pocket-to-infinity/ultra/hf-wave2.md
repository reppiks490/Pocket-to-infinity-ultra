# Pocket HF wave 2 — remaining 683 (2026-12-30, Dà approve-all)

Second wave from scout cache `ultra/tmp/discovery-hf-pwc-scout.json` (933 new − 250 wave-1 curated = 683).
Nothing executed/installed/imported. No weights downloaded at all. Repo NOT pushed (coordinator pushes once).

## Registered
- **683/683 registered, idx 15718–16400.** Registry was 15,717 at registration (parallel lanes had moved it from 15,183 brief state); backup `ultra/catalog-pre-hf-wave2-backup.sqlite`, BEGIN IMMEDIATE, idx from max re-checked in txn. Pocket total now **16,400**.
- Dedupe vs registry by URL: 0 duplicates. 12 name collisions kept as distinct records (distinct URL/kind, e.g. model vs space of same name; openai/whisper space vs GitHub repo).
- Kinds: model 154, ecosystem (dataset) 148, frontier 381 (space 114 + paper_implementation 189 + paper 78).
- Honest status: **567 downloaded_quarantined_pending_vet_activation, 116 metadata_only_no_source_repo, 0 invocable added** (invocable total unchanged 2,310).

## Downloaded (code/config only, quarantined `references/downloads/`)
- **567 items, 3.916 GB**: model 154/154 (0.126GB), dataset 132/148 (0.244GB), space 113/114 (0.060GB), paper_implementation 168/189 (3.486GB), paper 0/78 (metadata, no code repo).
- HF kinds: file-by-file allowlisted code/config (≤3MB/file, ≤40MB/repo, ≤600 files), LFS/weights/data skipped; POCKET-QUARANTINE-NOTE.txt per dir. Verified: 0 weight-extension files in HF quarantine dirs, 0 missing dirs.
- Paper implementations: `git clone --depth 1`, LFS skip-smudge, 150MB post-clone cap; 69 weight/data files stripped post-clone (110.6MB) and recorded.
- Manifest with per-item path/size/blocker/weights: `ultra/hf-wave2-manifest.json`; scripts `ultra/hf_wave2.py`, `ultra/register_hf_wave2.py`; log `ultra/hf-wave2-download.log`.

## Weights excluded (exact sizes + fetch command per item in manifest/blocker/entrypoint)
- 355 items have API-reported weights/data >0, summing ~240TB as reported by HF tree API (dataset shard sums dominate; 53 trees truncated at 10 pages so those are lower bounds). **162 items >10GB** (explicit owner decision per guardrail), 72 in 1–10GB, 121 <1GB. None downloaded, regardless of size.
- Largest excluded (GB, API-reported):

| kind | name | GB | license | fetch |
|---|---|---|---|---|
| dataset | LumineResearch/Lumine2-data | 41,015.1 | cc-by-4.0 | `huggingface-cli download --repo-type dataset LumineResearch/Lumine2-data` |
| dataset | mvp-lab/LLaVA-OneVision-1.5-Mid-Training-85M | 37,187.3 | apache-2.0 | `huggingface-cli download --repo-type dataset mvp-lab/LLaVA-OneVision-1.5-Mid-Training-85M` |
| dataset | mvp-lab/LLaVA-OneVision-2-Data-Part2 | 33,490.6 | unknown | `huggingface-cli download --repo-type dataset mvp-lab/LLaVA-OneVision-2-Data-Part2` |
| dataset | secemp9/arxiv-complete | 16,076.1 | other | `huggingface-cli download --repo-type dataset secemp9/arxiv-complete` |
| dataset | applied-ai-018/pretraining_v1-omega_books | 12,333.6 | unknown | `huggingface-cli download --repo-type dataset applied-ai-018/pretraining_v1-omega_books` |
| dataset | mvp-lab/LLaVA-OneVision-2.5-Streaming-Data | 11,031.2 | apache-2.0 | `huggingface-cli download --repo-type dataset mvp-lab/LLaVA-OneVision-2.5-Streaming-Data` |
| dataset | anisoleai/fineweb-tokenized | 8,157.9 | odc-by | `huggingface-cli download --repo-type dataset anisoleai/fineweb-tokenized` |
| dataset | commoncrawl/atlantic-cc-v1.0 | 8,006.7 | other | `huggingface-cli download --repo-type dataset commoncrawl/atlantic-cc-v1.0` |
| model | unsloth/DeepSeek-V4.1-Flash-1214-GGUF | 5,888.0 | mit | `huggingface-cli download unsloth/DeepSeek-V4.1-Flash-1214-GGUF` |
| dataset | HuggingFaceFW/finepdfs | 5,375.6 | odc-by | `huggingface-cli download --repo-type dataset HuggingFaceFW/finepdfs` |
| dataset | atom-in-the-universe/bild-deduped-4 | 4,258.2 | unknown | `huggingface-cli download --repo-type dataset atom-in-the-universe/bild-deduped-4` |
| dataset | HennyPr/ps2_hf2 | 3,502.3 | unknown | `huggingface-cli download --repo-type dataset HennyPr/ps2_hf2` |
| dataset | allenai/c4 | 3,221.8 | odc-by | `huggingface-cli download --repo-type dataset allenai/c4` |
| model | Alissonerdx/MAGI-2-ComfyUI | 3,113.3 | other | `huggingface-cli download Alissonerdx/MAGI-2-ComfyUI` |
| dataset | Maximilians/ps2_hf1 | 2,077.5 | unknown | `huggingface-cli download --repo-type dataset Maximilians/ps2_hf1` |
| model | unsloth/Qwen3.8-Flash-Next-GGUF | 1,863.3 | other | `huggingface-cli download unsloth/Qwen3.8-Flash-Next-GGUF` |
| model | AtomicChat/DeepSeek-V4.1-Flash-1214-Uncensored-GSQ-RCO-GGUF | 1,858.9 | mit | `huggingface-cli download AtomicChat/DeepSeek-V4.1-Flash-1214-Uncensored-GSQ-RCO-GGUF` |
| dataset | tiiuae/falcon-refinedweb | 1,677.0 | odc-by | `huggingface-cli download --repo-type dataset tiiuae/falcon-refinedweb` |
| model | 0bserverx/Qwen3.8-27B-Heretic-Abliterated-Uncensored-GGUF | 1,645.3 | apache-2.0 | `huggingface-cli download 0bserverx/Qwen3.8-27B-Heretic-Abliterated-Uncensored-GGUF` |
| model | moonshotai/Kimi-K3.1-Pro | 1,561.4 | other | `huggingface-cli download moonshotai/Kimi-K3.1-Pro` |

## License flags (study-only, prefixed in blocker + vet_flags)
- copyleft-study-only (3): VoiceOfML/VOMEBOOK (gpl-3.0), AiEDA/iDATA (gpl), mrfakename/tinyasr (gpl-3.0)
- non-commercial-study-only (15): huggingface/documentation-images (cc-by-nc-sa-4.0), markov-ai/cad-1000-hours (cc-by-nc-4.0), tatsu-lab/alpaca (cc-by-nc-4.0), hssd/hssd-hab (cc-by-nc-4.0), proj-persona/PersonaHub (cc-by-nc-sa-4.0), josie-labs/JOSIE-Live-0-Duplex-180H (cc-by-nc-4.0), filapro/cad-recode-v1.5 (cc-by-nc-4.0), HuggingFaceH4/no_robots (cc-by-nc-4.0), Sharpa-Robotics/SharpaDex-v1.0 (cc-by-nc-4.0), suno/bark (cc-by-nc-4.0), AI4Editing/MagicQuill (cc-by-nc-4.0), chitoyuuri/polymarket-l2-v3-1-archive (cc-by-nc-4.0), facebook/natural_reasoning (cc-by-nc-4.0), yisol/IDM-VTON (cc-by-nc-sa-4.0), facebook/DeFormer (cc-by-nc-4.0)
- sharealike-study-only (4): MRSAudio/MRSAudio (cc-by-sa-4.0), legacy-datasets/wikipedia (cc-by-sa-3.0), TinyNX/GroundInstruct (cc-by-sa-4.0), TelperionAI/capabilities-index (cc-by-sa-4.0)
- use-restricted-rail-study-only (8): bigscience/bloom (bigscience-bloom-rail-1.0), WarriorMama777/OrangeMixs (creativeml-openrail-m), Nerfgun3/bad_prompt (creativeml-openrail-m), prompthero/openjourney (creativeml-openrail-m), lllyasviel/ControlNet-v1-1 (openrail), lllyasviel/ControlNet (openrail), lllyasviel/IC-Light (creativeml-openrail-m), CompVis/stable-diffusion-v-1-4-original (creativeml-openrail-m)
- custom-license-vet-study-only (`other`/apple-amlr, 89) and license-unknown-vet-before-use (390, incl. all paper/paper-implementation entries whose repo license was not fetched) — vet before any activation/use. GGUF/abliterated/uncensored variants (53 by name) registered/downloaded config-only like the rest; no weights, not executed.

## Not downloaded (38 non-paper; +78 papers metadata-only)
16 datasets with empty/no code-config tree, 1 space HTTP 401 (gated file), 21 paper clones (8 over 150MB cap removed, 12 clone timeout 180s, 1 auth-required/private). Exact clone/fetch commands in each blocker.
- dataset aisa-group/PostTrainBench-Trajectories — no code/config files in tree; nothing downloaded; weights/data 0.0GB — fetch: huggingface-cli download --repo-type dataset aisa-group/PostTrainBench-Trajectories
- dataset pjpjq/blofin-oi-data — no code/config files in tree; nothing downloaded; weights/data 0.0GB — fetch: huggingface-cli download --repo-type dataset pjpjq/blofin-oi-data
- dataset MUNightmare/MUEcontent — no code/config files in tree; nothing downloaded; weights/data 0.0GB — fetch: huggingface-cli download --repo-type dataset MUNightmare/MUEcontent
- dataset Symato/cc — no code/config files in tree; nothing downloaded; weights/data 0.0GB — fetch: huggingface-cli download --repo-type dataset Symato/cc
- dataset gradio/frontend — no code/config files in tree; nothing downloaded; weights/data 0.0GB — fetch: huggingface-cli download --repo-type dataset gradio/frontend
- dataset ksolovev/fine-news — no code/config files in tree; nothing downloaded; weights/data 0.0GB — fetch: huggingface-cli download --repo-type dataset ksolovev/fine-news
- dataset AquaV/genshin-voices-separated — no code/config files in tree; nothing downloaded; weights/data 0.0GB — fetch: huggingface-cli download --repo-type dataset AquaV/genshin-voices-separated
- dataset banned-historical-archives/banned-historical-archives — no code/config files in tree; nothing downloaded; weights/data 0.0GB — fetch: huggingface-cli download --repo-type dataset banned-historical-archives/banned-historical-archives
- dataset pjpjq/bybit-oi-ws-data — no code/config files in tree; nothing downloaded; weights/data 0.0GB — fetch: huggingface-cli download --repo-type dataset pjpjq/bybit-oi-ws-data
- paper_implementation One Trajectory, Many Worlds: Scaling Robot Video-Action Data with Quality-Aware Generative — git clone timed out 180s; removed; clone: git clone --depth 1 https://github.com/Suchenl/ManyWorlds.git
- dataset superkaiba1/explore-persona-space-data — no code/config files in tree; nothing downloaded; weights/data 0.0GB — fetch: huggingface-cli download --repo-type dataset superkaiba1/explore-persona-space-data
- dataset willi19/autodex-gallery — no code/config files in tree; nothing downloaded; weights/data 0.0GB — fetch: huggingface-cli download --repo-type dataset willi19/autodex-gallery
- paper_implementation Can Video Generation Models Really Learn to Reason? — clone 156MB exceeds 150MB cap; removed; clone: git clone --depth 1 https://github.com/VideoGym/VideoGym.git
- dataset ACERobotics/ACE-Data-0 — no code/config files in tree; nothing downloaded; weights/data 0.0GB — fetch: huggingface-cli download --repo-type dataset ACERobotics/ACE-Data-0
- dataset Sharpa-Robotics/SharpaDex-v1.0 — no code/config files in tree; nothing downloaded; weights/data 0.0GB — fetch: huggingface-cli download --repo-type dataset Sharpa-Robotics/SharpaDex-v1.0
- dataset actiquest-dev/tarakanov-notes — no code/config files in tree; nothing downloaded; weights/data 0.0GB — fetch: huggingface-cli download --repo-type dataset actiquest-dev/tarakanov-notes
- paper_implementation Gamma-Zero (γ_0): A Coarse-to-Fine World-Action Model for Humanoid Loco-Manipulation — git clone timed out 180s; removed; clone: git clone --depth 1 https://github.com/Gamma-Robot/Gamma-Zero.git
- paper_implementation StateFlow: Modeling Out-of-Sight State Evolution of Video World Model — git clone timed out 180s; removed; clone: git clone --depth 1 https://github.com/SihuiJi/StateFlow.git
- paper_implementation SWE-Xplorer: Scaling Coding Agents through Iterative Tree Search — clone 382MB exceeds 150MB cap; removed; clone: git clone --depth 1 https://github.com/kagnlp/SWE-Xplorer.git
- dataset pablerdo/koichi_eval_data — no code/config files in tree; nothing downloaded; weights/data 0.0GB — fetch: huggingface-cli download --repo-type dataset pablerdo/koichi_eval_data
- dataset Mindykkyan/Taobao-ProductsAdsDB — no code/config files in tree; nothing downloaded; weights/data 0.0GB — fetch: huggingface-cli download --repo-type dataset Mindykkyan/Taobao-ProductsAdsDB
- paper_implementation UniVA-Skill: A Full-Stack Agent Harness for Video Production Automation — git clone timed out 180s; removed; clone: git clone --depth 1 https://github.com/UniVA-Verse/Univa-Skill.git
- paper_implementation RUA-Arena: Benchmarking Recursive Self-Improvement for Robot-Use Agents — git clone timed out 180s; removed; clone: git clone --depth 1 https://github.com/xwzhang221/RUA-Arena.git
- space Zveren001/LTX-2.3-10Eros — HF download HTTP 401; metadata only; weights/data 0.0GB — fetch: huggingface-cli download --repo-type space Zveren001/LTX-2.3-10Eros
- paper_implementation Covert Attenuation and Trainable Persistence of Antagonistic Behavior in LLMs — clone 298MB exceeds 150MB cap; removed; clone: git clone --depth 1 https://github.com/Guylaban/RAGE.git
- paper_implementation Which Interventions Leave the Training Set? Guidance and Composition in Exact Conditional  — git clone timed out 180s; removed; clone: git clone --depth 1 https://github.com/KhoiTrant68/cfm-collapse.git
- paper_implementation Language-Based Partition Testing — git clone timed out 180s; removed; clone: git clone --depth 1 https://github.com/fandango-fuzzer/tablao.git
- paper_implementation MetaEDA-Bench: Can AI Agents Build the Tools That Design Chips? — clone 454MB exceeds 150MB cap; removed; clone: git clone --depth 1 https://github.com/hahnyuan/MetaEDA-Bench.git
- paper_implementation B2B-Parts-Rec: A Novel Dataset to Study Business-to-Business Recommendation Problems — clone 225MB exceeds 150MB cap; removed; clone: git clone --depth 1 https://github.com/Infraste03/B2B-Parts-Rec.git
- paper_implementation Atlas: Persistent Spatial Memory for Map-Grounded World Generation — git clone timed out 180s; removed; clone: git clone --depth 1 https://github.com/odysseyml/atlas.git
- paper_implementation MnemBound: Fragment-Faithful, Event-False Recall in Multi-Tenant Agent Memory — clone 153MB exceeds 150MB cap; removed; clone: git clone --depth 1 https://github.com/adi271213/mnembound.git
- paper_implementation MIST: A Trace-Driven Tool for Multi-Service REST API Testing with Trace Shape Oracles — git clone timed out 180s; removed; clone: git clone --depth 1 https://github.com/miaoti/MIST.git
- paper_implementation Region-Weighted Full-Volume 3D Regression for Medical Image Translation Across Contrast, M — git clone timed out 180s; removed; clone: git clone --depth 1 https://github.com/NTUmdi-IMDL/W4.git
- paper_implementation VisualFD-27k: Building 27k-Hour Audio-Visual Full-Duplex Dialogue with Streaming Causal Vi — git clone timed out 180s; removed; clone: git clone --depth 1 https://github.com/SLAI-AITP-Team/VisualFD-27K.git
- paper_implementation Delete-to-Deceive: Weaponizing Prompt Injection Sanitizers in LLM Agents — git clone failed rc=128: fatal: could not read Username for 'https://github.com': terminal prompts disabled
; clone: git clone --depth 1 https://github.com/Noraex/Delete-to-Deceive.git
- paper_implementation Steering or Storing? Hijacking Latent Thoughts to Test How We Interpret Them — git clone timed out 180s; removed; clone: git clone --depth 1 https://github.com/MatanAshuach/steering-or-storing.git
- paper_implementation From Weight Sharing to Circuit Reuse: Enabling Silent Serial Computation in Looped Transfo — clone 159MB exceeds 150MB cap; removed; clone: git clone --depth 1 https://github.com/smart-pigsy/circuit-reuse-looped-lm.git
- paper_implementation THIRD-ARC: Diagnosing Perceptual Bottlenecks of LLM Agents in Interactive Games with Unkno — clone 290MB exceeds 150MB cap; removed; clone: git clone --depth 1 https://github.com/third-intelligence/THIRD-ARC.git

## Disk / guardrails
- Disk 66G free at brief → **63G free** after (3.916GB downloads + parallel lanes). 40G review guardrail not approached. No 429 from HF/GitHub.
- Next: per-item vet/activation only (small-model weights <1GB are the cheap candidates; >10GB weights need explicit decision); retry 21 failed paper clones solo if wanted.
