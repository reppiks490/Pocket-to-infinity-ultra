#!/usr/bin/env python3
"""New-horizons wave 2: download top batch quarantined ONLY.
No registry DB writes (parent single-writer registers later).
Shallow clones, LFS smudge skipped, license from LICENSE file,
static vet counts. NOTHING executed/installed/imported."""
import json, os, shutil, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from frontier_wave3 import license_of, scan, head_of, study_only

ROOT = Path.home() / "workspace/pocket-to-infinity"
FRONTIER = ROOT / "references/installed/frontier"
MANIFEST = ROOT / "ultra/new-horizons-wave2-manifest.json"
MAX_CUMULATIVE = 8 * 1024**3
MIN_FREE = 45 * 1024**3  # stop before disk free <45G (frontier wave4 in parallel)

# (rank, repo, category, score) — highest benefit/size from ranks 15-50;
# huge/GPU-heavy deferred (see DEFERRED).
BATCH = [
 (21,"karpathy/nanoGPT","research-training",84),
 (22,"juanfont/headscale","security-network",84),
 (24,"facebookresearch/faiss","vector-index",84),
 (25,"mastra-ai/mastra","agent-framework",83),
 (28,"vercel/ai","agent-sdk",83),
 (33,"pgvector/pgvector","vector-db",82),
 (34,"SWE-agent/SWE-agent","coding-agent",81),
 (35,"camel-ai/camel","multi-agent",81),
 (36,"ag-ui-protocol/ag-ui","agent-protocol",81),
 (39,"dbt-labs/dbt-core","data-transform",80),
 (41,"sktime/sktime","quant-ts-ml",79),
 (43,"algorithmicsuperintelligence/openevolve","research-evolution",79),
 (44,"NVIDIA-NeMo/Guardrails","security-llm",78),
 (45,"guardrails-ai/guardrails","security-llm",78),
 (47,"astroautomata/PySR","research-symbolic",78),
 (48,"man-group/ArcticDB","quant-tsdb",77),
 (49,"crystaldba/postgres-mcp","mcp",77),
 (50,"google-deepmind/concordia","research-simulation",77),
]
DEFERRED = [
 (15,"sgl-project/sglang",86,"GPU-heavy inference serving; deferred per task"),
 (16,"apache/airflow",86,"huge orchestration monorepo; deferred per task"),
 (17,"ray-project/ray",86,"huge distributed monorepo; deferred per task"),
 (18,"denoland/deno",85,"huge Rust runtime; deferred per task"),
 (19,"unslothai/unsloth",85,"GPU training + AGPL parts; deferred per task"),
 (20,"hiyouga/LlamaFactory",85,"GPU fine-tuning; deferred per task"),
 (23,"tailscale/tailscale",84,"large Go daemon; headscale taken instead this wave"),
 (26,"chroma-core/chroma",83,"large Rust/TS vector DB; next wave"),
 (27,"Kilo-Org/kilocode",83,"large coding-agent monorepo; next wave"),
 (29,"huggingface/lerobot",82,"GPU/robotics datasets; deferred per task"),
 (30,"typesense/typesense",82,"GPL-3.0 study-only C++ engine, large; next wave"),
 (31,"biomejs/biome",82,"large Rust toolchain monorepo; next wave"),
 (32,"Skyvern-AI/skyvern",82,"AGPL-3.0 study-only browser RPA, large; next wave"),
 (37,"weaviate/weaviate",80,"large Go vector DB + enterprise parts; next wave"),
 (38,"debezium/debezium",80,"large Java CDC monorepo; next wave"),
 (42,"falcosecurity/falco",79,"large C++/eBPF runtime security; next wave"),
 (46,"google-deepmind/open_spiel",78,"large C++ games/RL; next wave"),
]

def main():
    free0 = shutil.disk_usage(Path.home()).free
    print(f"start freeGB={free0/1e9:.1f} batch={len(BATCH)}", flush=True)
    results, failures, cumulative = [], [], 0
    stopped = None
    for rank, repo, cat, score in BATCH:
        owner, name = repo.split("/", 1)
        dest = FRONTIER / f"{owner}-{name}"
        free = shutil.disk_usage(Path.home()).free
        print(f"[{rank}] {repo} freeGB={free/1e9:.1f} cumGB={cumulative/1e9:.2f}", flush=True)
        if free < MIN_FREE:
            stopped = f"disk free {free/1e9:.1f}GB < 45GB before {repo}"
            print("STOP", stopped, flush=True); break
        if cumulative > MAX_CUMULATIVE:
            stopped = f"wave cap 8GB exceeded before {repo}"
            print("STOP", stopped, flush=True); break
        status = None
        if (dest / ".git").exists() and head_of(dest):
            status = "already_present_skipped"
        elif dest.exists():
            failures.append(dict(rank=rank, repo=repo, status="fail",
                                 error="dest exists without .git HEAD — skipped"))
            continue
        else:
            env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_LFS_SKIP_SMUDGE="1")
            try:
                p = subprocess.run(
                    ["git","clone","--depth","1","--no-tags","--single-branch",
                     f"https://github.com/{repo}.git", str(dest)],
                    capture_output=True, text=True, timeout=1200, env=env)
            except subprocess.TimeoutExpired:
                failures.append(dict(rank=rank, repo=repo, status="fail", error="clone timeout 1200s"))
                if dest.exists() and not head_of(dest):
                    shutil.rmtree(dest, ignore_errors=True)
                continue
            if p.returncode != 0:
                err = ((p.stderr or p.stdout) or "")[-500:].strip()
                if dest.exists() and not head_of(dest):
                    shutil.rmtree(dest, ignore_errors=True)
                failures.append(dict(rank=rank, repo=repo, status="fail", error=err))
                print(f"  FAIL {err[:200]}", flush=True); continue
            status = "downloaded"
        lic, lic_file = license_of(dest)
        if lic is None:
            lic = "NO LICENSE FILE FOUND"
        so, so_reason = study_only(lic)
        if "PostgreSQL" in lic:  # permissive, helper leaves it unclassified
            so, so_reason = False, None
        s = scan(dest)
        cumulative += s["bytes"]
        rec = dict(owner=owner, repo=name, full_repo=repo,
                   url=f"https://github.com/{repo}", rank=rank, score=score,
                   category=cat, license=lic, license_file=lic_file,
                   study_only=so, study_only_reason=so_reason,
                   size_mb=round(s["bytes"]/1e6, 1), head=head_of(dest),
                   vet=dict(files_scanned=s["files_scanned"], flags=s["flags"],
                            install_hooks=s["install_hooks"]),
                   manifest_sha256=s["manifest_sha256"], file_count=s["file_count"],
                   path=str(dest), status=status)
        results.append(rec)
        f = s["flags"]
        print(f"  {status} lic={lic} study_only={so} MB={rec['size_mb']} "
              f"head={str(rec['head'])[:12]} vet={f.get('shell_exec')}/{f.get('eval')}/"
              f"{f.get('network')}/{f.get('credential_access')} cumGB={cumulative/1e9:.2f}", flush=True)
        MANIFEST.write_text(json.dumps(dict(
            wave="new-horizons-wave2", date="2026-12-30", quarantined_only=True,
            registry_db_written=False, results=results, failures=failures,
            deferred=[dict(rank=r, repo=repo, score=sc, reason=why) for r, repo, sc, why in DEFERRED],
            cumulative_bytes=cumulative, free_bytes_start=free0,
            free_bytes_after=shutil.disk_usage(Path.home()).free,
            stopped_reason=stopped), indent=1))
    free1 = shutil.disk_usage(Path.home()).free
    MANIFEST.write_text(json.dumps(dict(
        wave="new-horizons-wave2", date="2026-12-30", quarantined_only=True,
        registry_db_written=False, results=results, failures=failures,
        deferred=[dict(rank=r, repo=repo, score=sc, reason=why) for r, repo, sc, why in DEFERRED],
        cumulative_bytes=cumulative, free_bytes_start=free0,
        free_bytes_after=free1, stopped_reason=stopped), indent=1))
    print(f"DONE downloaded={sum(1 for r in results if r['status']=='downloaded')} "
          f"present={sum(1 for r in results if r['status']!='downloaded')} "
          f"failures={len(failures)} GB={cumulative/1e9:.2f} "
          f"freeGB {free0/1e9:.1f}->{free1/1e9:.1f} stopped={stopped}", flush=True)

if __name__ == "__main__":
    main()
