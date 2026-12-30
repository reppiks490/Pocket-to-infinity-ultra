#!/usr/bin/env python3
"""Wave3 curated top50 + download batch (28). Quarantine only: shallow clone,
nothing executed/installed/imported, no git commands inside clones, registry untouched."""
import json, os, re, shutil, subprocess, sys
from pathlib import Path

ROOT = Path.home()/"workspace/pocket-to-infinity"
DEST = ROOT/"references/downloads"
CANDS = {c["name"].lower(): c for c in json.load(open("/tmp/wave3-candidates.json"))["candidates"]}

# (repo, curated_score, why, download?)
TOP50 = [
 ("DietrichGebert/ponytail",94,"222k-star lazy-senior-dev agent skill: minimal-code discipline for coding agents",True),
 ("rtk-ai/rtk",93,"CLI proxy cutting LLM token use 60-90% on dev commands; single Rust binary",True),
 ("zhayujie/CowAgent",92,"Personal AI assistant + agent harness: planning, tools, skills, self-evolution",True),
 ("Mintplex-Labs/anything-llm",91,"All-in-one local LLM/RAG workspace; own-your-intelligence stack",True),
 ("VectifyAI/PageIndex",90,"Vectorless reasoning-based document index RAG (no embeddings)",True),
 ("DayuanJiang/next-ai-draw-io",90,"Chat-to-diagram draw.io web/desktop + MCP server",True),
 ("wanshuiyin/Auto-claude-code-research-in-sleep",89,"ARIS: markdown-only autonomous ML research skills + MCP bridges",True),
 ("Jakeschincariol/day-trader-skill",89,"11 day-trading skills: chart scans, news timing, entries (Icarus-adjacent)",True),
 ("Mathieu2301/TickWire",88,"TS market-data toolkit: official sources, local indicators, backtesting",True),
 ("google/tf-quant-finance",88,"Google high-performance quant finance library (pricing/risk math)",True),
 ("51bodila/quant-trading-math",87,"148 tested quant-math functions: sizing, risk, microstructure formulas",True),
 ("coding-kitties/investing-algorithm-framework",87,"Full quant framework: develop, backtest, deploy trading algorithms",True),
 ("YichengYang-Ethan/oracle3-prediction-market-agent",86,"Prediction-market trading engine + MCP; fee-adjusted no-arb detection",True),
 ("StarTrail-org/LEANN",88,"MLsys26 best-paper low-storage RAG index (97% storage cut claim)",True),
 ("HelixDB/helix-db",87,"Rust OLTP graph DB with native vector + full-text search",True),
 ("OthmanAdi/planning-with-files",88,"Markdown planning skill: resumable agent work across sessions",True),
 ("EverMind-AI/EverOS",87,"Local-first shared markdown memory across all AI agents",True),
 ("microsoft/agent-governance-toolkit",87,"Agent governance: policy, zero-trust identity, sandboxing (defensive)",True),
 ("NVIDIA/SkillSpector",89,"Security scanner for AI agent skills: malicious-pattern detection (defensive)",True),
 ("ast-grep/ast-grep",86,"Rust structural code search/lint/rewrite (AST, not regex)",True),
 ("pydantic/monty",86,"Secure Rust Python sandbox for AI-written code (defensive)",True),
 ("OpenBMB/VoxCPM",88,"Tokenizer-free multilingual TTS + voice design",True),
 ("k2-fsa/sherpa-onnx",85,"Offline speech: STT/TTS/diarization/enhancement on ONNX, runs anywhere",True),
 ("OpenRLHF/OpenRLHF",87,"Scalable agentic RL framework on Ray (PPO/DAPO/GRPO)",True),
 ("dora-rs/dora",84,"Dataflow-oriented robotics middleware (Rust/Python)",True),
 ("tracel-ai/burn",86,"Next-gen Rust tensor/DL framework, backend-flexible",True),
 ("ahujasid/mcp-for-blender",85,"Blender control via MCP for any LLM (GPL-3.0 study-only)",True),
 ("firecrawl/firecrawl-mcp-server",85,"Official Firecrawl MCP: search/scrape/interact for agents",True),
 # deferred (batch cap / size / GPU / next wave)
 ("wshobson/agents",88,"Marketplace of plugins/agents/skills for Claude Code/Codex/Cursor",False),
 ("apify/apify-mcp-server",86,"Apify MCP: social/search/maps data extraction for agents",False),
 ("tradermonty/claude-trading-skills",87,"Equity/trader Claude skills: market analysis, charting, macro",False),
 ("neuml/txtai",86,"All-in-one semantic search + LLM orchestration framework",False),
 ("ag2ai/faststream",84,"Async Python event-driven services over Kafka/Rabbit/NATS/Redis",False),
 ("google/elephant-goldfish-model",87,"Plugin for designing/reviewing software with agents",False),
 ("microsoft/FreeHand",86,"Agent-harness research: preset workflows vs weaker models",False),
 ("tirth8205/code-review-graph",86,"Local code-intelligence graph for MCP/CLI review",False),
 ("smol-machines/smolvm",84,"Embeddable branchable VM to run agents safely locally",False),
 ("QwenAudio/CosyVoice",86,"Multilingual voice generation: inference/training/deployment",False),
 ("DLR-RM/stable-baselines3",85,"Reliable PyTorch RL algorithms (basename collision: registry skill 6816)",False),
 ("RLinf/RLinf",84,"RL infrastructure for embodied + agentic AI",False),
 ("jrouwe/JoltPhysics",84,"Multicore rigid-body physics/collision (C++)",False),
 ("gonum/gonum",82,"Go numeric libraries: matrices, stats, optimization",False),
 ("sxyazi/yazi",84,"Blazing-fast Rust terminal file manager, async I/O",False),
 ("pranshuparmar/witr",83,"Trace why a process/port/container/file is running",False),
 ("hoppscotch/hoppscotch",86,"Open-source API development ecosystem (Postman alternative)",False),
 ("bilibili/GPT-SoVITS",87,"Few-shot voice cloning TTS from 1 minute of audio (GPU for training)",False),
 ("labmlai/annotated_deep_learning_paper_implementations",88,"60+ annotated DL paper implementations with side-by-side notes",False),
 ("microsoft/agent-lightning",85,"Trainer to light up AI agents with RL, minimal code change",False),
 ("bytecodealliance/wasmtime",85,"Fast secure WebAssembly runtime (sandbox substrate)",False),
 ("CoplayDev/unity-mcp",84,"Unity Editor bridge MCP for LLM game-dev tools",False),
]
assert len(TOP50)==50, len(TOP50)
PERMISSIVE={"MIT","Apache-2.0","BSD-2-Clause","BSD-3-Clause","ISC","MPL-2.0","Unlicense","CC0-1.0","PostgreSQL","0BSD","Zlib"}
VET={"shell":re.compile(r"\b(subprocess|os\.system|exec\(|spawn|child_process)\b"),
     "eval":re.compile(r"\b(eval\(|exec\(|Function\()\b"),
     "net":re.compile(r"\b(requests\.|urllib|fetch\(|axios|socket\.)\b"),
     "cred":re.compile(r"(api[_-]?key|secret|password|token)",re.I)}

DEST.mkdir(parents=True, exist_ok=True)
manifest=[]; total=0
for repo,score,why,dl in TOP50:
    c=CANDS[repo.lower()]
    entry={"name":repo,"repo_url":c["repo_url"],"stars":c["stars"],"license":c["license"],
           "category":c["category"],"score":score,"why":why,"description":c["description"],
           "language":c["language"],"pushed_at":c["pushed_at"],
           "github_size_kb":c["size_kb_github"],"downloaded_path":None,"size_bytes":None,
           "size_mb":None,"study_only":c["license"] not in PERMISSIVE,"status":"deferred"}
    if dl:
        free=shutil.disk_usage(ROOT).free/1e9
        if free<50: entry["status"]="deferred-disk-guardrail"; manifest.append(entry); continue
        if total>4e9: entry["status"]="deferred-wave-cap"; manifest.append(entry); continue
        dest=DEST/repo.replace("/","-")
        entry["downloaded_path"]=str(dest.relative_to(ROOT))
        if dest.exists() and any(dest.iterdir()):
            entry["status"]="already-present"
        else:
            # head via ls-remote (no git inside clone)
            try:
                lr=subprocess.run(["git","ls-remote",c["repo_url"]+".git","HEAD"],
                    capture_output=True,text=True,timeout=60,
                    env={**os.environ,"GIT_TERMINAL_PROMPT":"0"})
                entry["head"]=(lr.stdout.split() or [None])[0]
            except Exception as e: entry["head"]=None
            env={**os.environ,"GIT_LFS_SKIP_SMUDGE":"1","GIT_TERMINAL_PROMPT":"0"}
            r=subprocess.run(["git","clone","--depth","1","--no-tags","--single-branch",
                "--config","core.hooksPath=/dev/null","--config","core.fsmonitor=false",
                c["repo_url"]+".git",str(dest)],capture_output=True,text=True,timeout=600,env=env)
            entry["status"]="downloaded" if r.returncode==0 else f"failed:{r.stderr.strip()[-200:]}"
            print(repo,entry["status"],flush=True)
        if dest.exists():
            size=0; vet={k:0 for k in VET}; scanned=0; lic_files=[]
            for p in dest.rglob("*"):
                if ".git" in p.parts: 
                    if p.is_file(): size+=p.stat().st_size
                    continue
                if p.is_file():
                    try: sz=p.stat().st_size
                    except OSError: continue
                    size+=sz
                    if p.name.upper().startswith(("LICENSE","LICENCE","COPYING")) and len(p.parts)-len(dest.parts)<=2:
                        lic_files.append(str(p.relative_to(dest)))
                    if sz<1_000_000 and scanned<20000 and p.suffix.lower() in {
                        ".py",".js",".ts",".tsx",".rs",".go",".md",".sh",".json",".toml",".yaml",".yml",".txt",".cpp",".c",".h"}:
                        try: t=p.read_text(errors="ignore")
                        except OSError: continue
                        scanned+=1
                        for k,rx in VET.items(): vet[k]+=len(rx.findall(t))
            entry.update(size_bytes=size,size_mb=round(size/1e6,1),vet=vet,license_files=lic_files)
            if entry["status"] in ("downloaded","already-present"): total+=size
    manifest.append(entry)

out={"wave":"new-horizons-wave3","date":"2026-12-30","scouted_raw_hits":947,"unique_seen":820,
     "dup_registry_url":133,"dup_prior_or_installed":13,"new_candidates":660,
     "downloaded_count":sum(1 for e in manifest if e["status"] in ("downloaded","already-present")),
     "downloaded_bytes":total,"disk_free_gb":round(shutil.disk_usage(ROOT).free/1e9,1),
     "quarantine":"references/downloads/","registry_written":False,"executed":False,
     "top50":manifest}
(ROOT/"ultra/new-horizons-wave3-manifest.json").write_text(json.dumps(out,indent=1))
print(json.dumps({k:v for k,v in out.items() if k!="top50"},indent=1))
for e in manifest:
    print(e["score"],e["status"],e["size_mb"],e["license"],"study" if e["study_only"] else "",e["name"])
