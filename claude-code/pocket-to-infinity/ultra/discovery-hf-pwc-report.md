# Pocket discovery — Hugging Face + Papers/arXiv (2026-12-30)

Registry was READ-ONLY; parent registers. Nothing downloaded was executed. No weights/data >500MB downloaded (in fact no weights/data at all for HF kinds — code/config only).

## Counts

- Scouted raw hits: **1400** (HF models/datasets/spaces trending+downloads+likes top-100 each; HF daily papers 3×100; arXiv cs.AI/LG/CL/CV/RO/SE 6×50 recent)
- Unique candidates: **937**; duplicates vs registry (name/url/github/hf-id, 11,936 records): **4**
- New (not in registry): **933** (model 224, dataset 198, space 174, paper_implementation 239, paper 98)
- Curated manifest: **250** — {'dataset': 50, 'model': 70, 'paper_implementation': 50, 'space': 60, 'paper': 20} (GGUF/abliterated/uncensored model variants excluded from curation; category/author caps for diversity)
- Downloaded quarantined: **53** — {'model': 16, 'dataset': 10, 'paper_implementation': 11, 'space': 16}, **0.614 GB** total
- Disk after: `/dev/mapper/rv  150G   83G   68G  56% /home/hatch` (guardrail 40G free — well clear)
- Manifest: `ultra/discovery-hf-pwc-manifest.json` [{name,url,kind_suggested,category,description,popularity,license,downloaded_path,size_bytes,blocker}]
- Scripts: `ultra/discovery_hf_pwc.py` (scout), `ultra/discovery_hf_pwc_download.py` (curate+download); scout cache `ultra/tmp/discovery-hf-pwc-scout.json` (all 933 new, for a second wave)

## Method / guardrails

- Papers With Code: `paperswithcode.com/api` now redirects to HF Papers (PwC shut down into HF) — used HF daily_papers (upvotes/githubRepo/githubStars) + arXiv API (only entries with a GitHub link kept as implementations) instead.
- HF models/datasets/spaces: file-by-file code/config only (allowlisted extensions, ≤3MB/file, ≤40MB/repo, LFS/weights/data skipped), quarantine `references/downloads/hf-{model,dataset,space}-<slug>/` with POCKET-QUARANTINE-NOTE.txt. Each manifest blocker records weights/data size + exact `huggingface-cli download …` command for later.
- Paper implementations: `git clone --depth 1` to `references/downloads/paper-<owner>-<repo>/`, GitHub-size pre-check ≤120MB, post-check ≤150MB (WebsiteBench exceeded and was removed).
- Incident: first attempt git-cloned nvidia/simready-assets and it pulled 611MB of assets despite LFS-skip (tree API truncates at 1000 entries/page); killed, deleted, switched to file-by-file method above. Final batch is clean.
- Gated/private/NSFW-flagged HF entries skipped at scout (counted in scouted_raw). Licenses from HF tags / GitHub API; `unknown` needs vet before activation, esp. spaces.

## Downloaded batch (53)

| kind | name | MB | license | category |
|---|---|---|---|---|
| dataset | cais/mmlu | 0.20 | mit | question-answering |
| dataset | wikimedia/wikipedia | 0.13 | cc-by-sa-3.0 | text-generation |
| dataset | HuggingFaceFW/fineweb | 0.05 | odc-by | text-generation |
| dataset | aimar00/OpenFrontier-10K | 0.02 | mit | text-generation |
| dataset | roneneldan/TinyStories | 0.02 | cdla-sharing-1.0 | text-generation |
| dataset | m-a-p/FineFineWeb | 0.01 | apache-2.0 | text-classification |
| dataset | Salesforce/wikitext | 0.01 | cc-by-sa-3.0 | text-generation |
| dataset | openai/gsm8k | 0.01 | mit | text-generation |
| dataset | Anthropic/hh-rlhf | 0.01 | mit | dataset |
| dataset | fka/prompts.chat | 0.00 | cc0-1.0 | question-answering |
| model | openai-community/gpt2 | 6.23 | mit | text-generation |
| model | openai/whisper-large-v3 | 4.65 | apache-2.0 | automatic-speech-recognition |
| model | stabilityai/stable-diffusion-xl-base-1.0 | 3.20 | openrail++ | text-to-image |
| model | cross-encoder/ms-marco-MiniLM-L6-v2 | 1.53 | apache-2.0 | text-ranking |
| model | sentence-transformers/all-MiniLM-L6-v2 | 1.34 | apache-2.0 | sentence-similarity |
| model | sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 | 1.11 | apache-2.0 | sentence-similarity |
| model | BAAI/bge-small-en-v1.5 | 1.04 | mit | feature-extraction |
| model | google-bert/bert-base-uncased | 0.72 | apache-2.0 | fill-mask |
| model | Qwen/Qwen4-35B-A3B | 0.31 | apache-2.0 | image-text-to-text |
| model | deepseek-ai/DeepSeek-V4.1-Flash-1214 | 0.26 | mit | image-text-to-text |
| model | Qwen/Qwen3.8-27B | 0.22 | apache-2.0 | image-text-to-text |
| model | deepseek-ai/DeepSeek-R1 | 0.11 | mit | text-generation |
| model | BAAI/bge-m3 | 0.09 | mit | sentence-similarity |
| model | zai-org/GLM-5.4 | 0.08 | other | text-generation |
| model | Comfy-Org/MiniMax-H3 | 0.01 | other | diffusion-single-file |
| model | Comfy-Org/Wan-2.2 | 0.01 | apache-2.0 | image-to-video |
| paper_implementation | PixelWorld: Physically Consistent Video Generation with Pixel Programming | 118.41 | Apache-2.0 | arxiv:2612.47147 |
| paper_implementation | Omni-Agent: Harnessing Agents for Any Modality | 115.33 | MIT | arxiv:2612.35524 |
| paper_implementation | MiniSkydive: Exploring Open-Source Full-Duplex Agents for Real-Time Computer Use | 95.60 | Apache-2.0 | arxiv:2612.35593 |
| paper_implementation | VOVR: Effective Vision-Only Video Restoration | 87.96 | MIT | arxiv:2612.37737 |
| paper_implementation | Nested-MoE: Learning a Model Family Across Memory Budgets from One Pretrained Mo | 45.43 | Apache-2.0 | arxiv:2612.37744 |
| paper_implementation | LLaVA-OneVision-2.5: Towards Codec-Native Full-Frame-Rate Streaming Intelligence | 42.77 | MIT | arxiv:2612.38897 |
| paper_implementation | PixRenderer: VAE-Free Streaming Generative Reference Rendering | 42.02 | Apache-2.0 | arxiv:2612.41443 |
| paper_implementation | Organizational AGI: From Autonomous Agents to Self-Evolving Organizations | 25.34 | MIT | arxiv:2612.31967 |
| paper_implementation | Parallelizing Flows for One-Pass Action Generation | 7.00 | unknown (check repo/paper) | arxiv:2612.37079 |
| paper_implementation | LossSlice: Decoupling Context Access from Token Updates in Shared-KV Transformer | 2.36 | unknown (check repo/paper) | arxiv:2612.46746 |
| paper_implementation | WorkX: A Privacy-first and Cost-efficient AI Assistant | 2.08 | unknown (check repo/paper) | arxiv:2612.36899 |
| space | HuggingFaceTB/smol-training-playbook | 2.55 | unknown | docker |
| space | OpenEvals/local-llm-leaderboard | 1.53 | unknown | static |
| space | microsoft/TRELLIS.2 | 1.31 | mit | gradio |
| space | DontPlanToEnd/UGI-Leaderboard | 1.14 | apache-2.0 | docker |
| space | enzostvs/deepsite | 0.66 | mit | docker |
| space | open-llm-leaderboard/open_llm_leaderboard | 0.58 | apache-2.0 | docker |
| space | Qwen/Qwen3-TTS | 0.40 | apache-2.0 | gradio |
| space | prithivMLmods/Qwen-Image-Edit-2511-LoRAs-Fast | 0.17 | apache-2.0 | gradio+mcp-server |
| space | selfit-camera/Omni-Image-Editor | 0.13 | mit | gradio |
| space | mteb/leaderboard | 0.05 | mit | docker |
| space | r3gm/wan2-2-fp8da-aoti-preview | 0.04 | unknown | gradio+mcp-server |
| space | hugging-apps/bfs-best-face-swap | 0.02 | unknown | gradio+mcp-server |
| space | zerogpu-aoti/wan2-2-fp8da-aoti-faster | 0.02 | unknown | gradio+mcp-server |
| space | Kwai-Kolors/Kolors-Virtual-Try-On | 0.02 | apache-2.0 | gradio |
| space | black-forest-labs/FLUX.1-dev | 0.01 | mit | gradio |
| space | not-lain/background-removal | 0.01 | mit | gradio+mcp-server |

## Notable scouted-but-not-downloaded (in manifest, with fetch commands in blocker)

- dataset **nvidia/simready-assets** (dataset, cc-by-4.0) — Welcome to NVIDIA SimReady Assets Welcome to NVIDIA's open-source SimReady Assets dataset! SimReady Central br
- model **MiniMaxAI/MiniMax-H3** (image-text-to-video, other) — image-text-to-video model via minimax-h3; tags: minimax-h3, diffusers, safetensors, text-to-video, image-to-vi
- model **thinkingmachines/Inkling-2-Mini** (image-text-to-text, apache-2.0) — image-text-to-text model via transformers; tags: transformers, safetensors, inkling2_loop, image-text-to-text,
- model **meta-models/Muse-Glimmer-1.5-30B** (image-text-to-text, apache-2.0) — image-text-to-text model via transformers; tags: transformers, safetensors, muse_glimmer, image-text-to-text, 
- dataset **harness-hub/UltraTerminal** (dataset, other) — UltraTerminal UltraTerminal is an inventory of 4,923 runnable agent tasks for reinforcement learning, covering
- dataset **MoreThought/Fable-5.1-Max-Reasoning-Filtered-10000x** (text-generation, apache-2.0) — Dataset Description This dataset contains 10,000 agentic coding and reasoning multi-turn high-quality traces g
- dataset **XiaomiMiMo/MiMo-V2.6-RL-oss** (dataset, apache-2.0) — Agentic RL Environments RL training environments for LLM agents. Domain Task Family Verifier Code Software eng
- dataset **HuggingFaceFW/fineweb-edu** (text-generation, odc-by) — 📚 FineWeb-Edu 1.3 trillion tokens of the finest educational data the 🌐 web has to offer Paper: https://arxiv.o
- dataset **allenai/objaverse** (dataset, odc-by) — Objaverse Objaverse is a Massive Dataset with 800K+ Annotated 3D Objects. More documentation is coming soon. I
- model **mistralai/NemoChonk-Nano-95B-A7B-Preview** (image-text-to-text, other) — image-text-to-text model via unknown library; tags: vLLM, conversational, image-text-to-text, en, fr, de, es, 
- model **sentence-transformers/all-mpnet-base-v2** (sentence-similarity, apache-2.0) — sentence-similarity model via sentence-transformers; tags: sentence-transformers, pytorch, onnx, safetensors, 
- model **argmaxinc/whisperkit-coreml** (automatic-speech-recognition, mit) — automatic-speech-recognition model via whisperkit; tags: whisperkit, coreml, whisper, asr, quantized, automati
- model **moonshotai/Kimi-K3** (image-text-to-text, other) — image-text-to-text model via transformers; tags: transformers, safetensors, kimi_k3, feature-extraction, compr
- model **deepseek-ai/DeepSeek-V3.2** (text-generation, mit) — text-generation model via transformers; tags: transformers, safetensors, deepseek_v32, text-generation, base_m
- model **baidu/Unlimited-OCR** (image-text-to-text, mit) — image-text-to-text model via transformers; tags: transformers, safetensors, unlimited_ocr, feature-extraction,
- model **google-t5/t5-small** (translation, apache-2.0) — translation model via transformers; tags: transformers, pytorch, tf, jax, rust, onnx, safetensors, t5
- model **Comfy-Org/Z-Image-Turbo** (diffusion-single-file, apache-2.0) — diffusion-single-file model via diffusion-single-file; tags: diffusion-single-file, comfyui, base_model:Tongyi
- model **BAAI/bge-reranker-v2-m3** (text-classification, apache-2.0) — text-classification model via sentence-transformers; tags: sentence-transformers, safetensors, xlm-roberta, te
- model **openai/gpt-oss-120b** (text-generation, apache-2.0) — text-generation model via transformers; tags: transformers, safetensors, gpt_oss, text-generation, vllm, conve
- model **Alibaba-NLP/gte-multilingual-base** (sentence-similarity, apache-2.0) — sentence-similarity model via sentence-transformers; tags: sentence-transformers, safetensors, gte, feature-ex
- model **autogluon/chronos-2** (time-series-forecasting, apache-2.0) — time-series-forecasting model via chronos-forecasting; tags: chronos-forecasting, safetensors, t5, time series
- dataset **google/fleurs** (automatic-speech-recognition, cc-by-4.0) — FLEURS Fleurs is the speech version of the FLoRes machine translation benchmark. We use 2009 n-way parallel se
- model **deepseek-ai/DeepSeek-V4.1-Flash-1017** (image-text-to-text, mit) — image-text-to-text model via transformers; tags: transformers, safetensors, deepseek_v41, text-generation, ima
- dataset **TheAgenticDataCompany/open-yap-1k** (audio-to-audio, cc-by-4.0) — Open Yap 1K: 1,000 hours of full-duplex natural conversation, free for commercial use Today we're releasing Op
- model **Tongyi-MAI/Z-Image-Turbo** (text-to-image, apache-2.0) — text-to-image model via diffusers; tags: diffusers, safetensors, text-to-image, en, arxiv:2511.22699, arxiv:25

## Blockers / failures

- dataset nvidia/simready-assets: no code/config files found in repo tree; nothing downloaded
- model MiniMaxAI/MiniMax-H3: code/non-LFS payload 104.6MB exceeds 40MB code-only cap; not downloaded
- dataset harness-hub/UltraTerminal: no code/config files found in repo tree; nothing downloaded
- paper_implementation 3DGameAgentBench: Evaluating Coding Agents under Changing Game Requirements: github repo 160MB exceeds 120MB cap; clone manually: git clone --depth 1 https://github.com/suyoumo/3DGameAgentBench
- paper_implementation WebsiteBench: Can AI Agents Rebuild Websites Through Browser Exploration?: clone exceeded 150MB post-check; removed
- paper_implementation BeyondDRC: Stress-Testing LLM Agents Against Human Experts in Analog IC Layout: github repo 200MB exceeds 120MB cap; clone manually: git clone --depth 1 https://github.com/LiixTT/BeyondDRC
- paper_implementation Multivac-RSI: Enabling General Recursive Self-Improvement with a Unified Loop an: github api check failed: HTTP Error 403: rate limit exceeded

## Suggested registration (parent)

- Register manifest 250 as new records (kind_suggested → kind; downloaded 53 as downloaded_quarantined_pending_vet_activation with downloaded_path/size_bytes; rest metadata-only with blocker as fetch note).
- Second wave available from scout cache: 933-250=683 remaining new candidates without re-scouting.
- Small-model activation candidates once vetted (weights <~1GB, fetch command in blocker): sentence-transformers/all-MiniLM-L6-v2, BAAI/bge-small-en-v1.5, cross-encoder/ms-marco-MiniLM-L6-v2, openai-community/gpt2, google-bert/bert-base-uncased.
- MCP-server spaces in batch (directly invocable after vet): zerogpu-aoti/wan2-2-fp8da-aoti-faster, prithivMLmods/Qwen-Image-Edit-2511-LoRAs-Fast, hugging-apps/bfs-best-face-swap, not-lain/background-removal, r3gm/wan2-2-fp8da-aoti-preview.
