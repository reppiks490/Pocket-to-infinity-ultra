#!/usr/bin/env python3
"""Pocket ULTRA Lane 2 / T-014: deferred downloads, quarantined ONLY.
Deferred 17 from new-horizons-wave2 + honorable mentions if disk allows.
Shallow clones, LFS smudge skipped, license from LICENSE file, static vet.
NOTHING executed/installed/imported. Registry written separately single-writer.
Sizing: unauthenticated GitHub API rate-limited (403, shared IP) 2026-12-30,
so sizes are measured actual shallow-clone bytes, sequential, with wave cap
8GiB and disk floor 42GiB free (guardrail review at 40G; Lane 1 in parallel).
Huge/GPU repos ordered last within deferred set."""
import json, os, shutil, sqlite3, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from frontier_wave3 import license_of, scan, head_of, study_only

ROOT = Path.home() / "workspace/pocket-to-infinity"
FRONTIER = ROOT / "references/installed/frontier"
MANIFEST = ROOT / "ultra/deferred-downloads-wave-manifest.json"
DB = ROOT / "index/catalog.sqlite"
MAX_CUMULATIVE = 8 * 1024**3
MIN_FREE = 42 * 1024**3

# (repo, category, score_or_None, group, why) — deferred 17 first (smaller/
# likely-cheaper first, huge/GPU last), then honorable mentions benefit/size.
BATCH = [
 # deferred 17
 ("google-deepmind/open_spiel","research-games",78,"deferred17","RL/search imperfect-information games; game-theory core"),
 ("falcosecurity/falco","security-runtime",79,"deferred17","eBPF runtime security detection (defensive)"),
 ("Skyvern-AI/skyvern","browser-rpa",82,"deferred17","Vision+LLM browser workflow automation; AGPL study-only"),
 ("typesense/typesense","search",82,"deferred17","Typo-tolerant + vector/hybrid search; GPL study-only"),
 ("biomejs/biome","dev-infra",82,"deferred17","Rust formatter/linter/toolchain JS/TS"),
 ("chroma-core/chroma","vector-db",83,"deferred17","Embedding/search store self-host"),
 ("weaviate/weaviate","vector-db",80,"deferred17","Hybrid-search vector DB; enterprise parts excluded"),
 ("debezium/debezium","data-cdc",80,"deferred17","Low-latency CDC for databases"),
 ("Kilo-Org/kilocode","coding-agent",83,"deferred17","IDE/terminal coding agent; skills/hooks vet before activation"),
 ("tailscale/tailscale","security-network",84,"deferred17","WireGuard mesh VPN daemon (defensive; headscale already held)"),
 ("unslothai/unsloth","training",85,"deferred17","Fast LoRA/QLoRA fine-tuning GPU; AGPL parts study-only"),
 ("hiyouga/LlamaFactory","training",85,"deferred17","Unified fine-tuning 100+ LLMs/VLMs GPU"),
 ("huggingface/lerobot","robotics",82,"deferred17","Robot datasets/policies/teleop; LFS datasets skipped"),
 ("sgl-project/sglang","inference",86,"deferred17","High-performance LLM serving GPU"),
 ("denoland/deno","dev-runtime",85,"deferred17","Secure JS/TS runtime explicit permissions"),
 ("ray-project/ray","distributed",86,"deferred17","Distributed Python AI compute engine"),
 ("apache/airflow","data-orchestration",86,"deferred17","Workflow orchestration standard huge monorepo"),
 # honorable mentions, benefit/size order
 ("SWE-agent/mini-swe-agent","coding-agent",None,"honorable","Minimal SWE agent MIT"),
 ("blazickjp/arxiv-mcp-server","mcp-research",None,"honorable","arXiv research MCP server"),
 ("stefan-jansen/zipline-reloaded","quant-backtest",None,"honorable","Zipline backtesting reloaded"),
 ("openai/mle-bench","eval",None,"honorable","MLE-bench ML engineering benchmark"),
 ("sierra-research/tau2-bench","eval",None,"honorable","tau2 agent benchmark"),
 ("laude-institute/terminal-bench","eval",None,"honorable","Terminal agent benchmark"),
 ("FiloSottile/age","security-crypto",None,"honorable","age file encryption (defensive)"),
 ("getsops/sops","security-secrets",None,"honorable","Secrets encryption for config (defensive)"),
 ("stripe/agent-toolkit","agent-tools",None,"honorable","Stripe agent toolkit"),
 ("docker/mcp-gateway","mcp",None,"honorable","Docker MCP gateway"),
 ("ibis-project/ibis","data-sql",None,"honorable","Portable dataframe/SQL API"),
 ("malloydata/malloy","data-sql",None,"honorable","Malloy data language"),
 ("pipecat-ai/pipecat","voice-agent",None,"honorable","Real-time voice/multimodal agent framework"),
 ("livekit/agents","voice-agent",None,"honorable","LiveKit voice agents framework"),
 ("microsoft/OmniParser","vision-agent",None,"honorable","Screen parsing for GUI agents"),
 ("simular-ai/Agent-S","computer-agent",None,"honorable","Computer-use agent framework"),
 ("kuzudb/kuzu","graph-db",None,"honorable","Embedded graph database"),
 ("unitycatalog/unitycatalog","data-catalog",None,"honorable","Unity Catalog open data catalog"),
 ("Eventual-Inc/Daft","data-engine",None,"honorable","Distributed dataframe engine"),
 ("awslabs/mcp","mcp",None,"honorable","AWS MCP servers monorepo"),
 ("cilium/tetragon","security-ebpf",None,"honorable","eBPF security observability (defensive)"),
 ("trufflesecurity/trufflehog","security-secrets",None,"honorable","Secret scanning defensive; AGPL study-only"),
 ("FalkorDB/FalkorDB","graph-db",None,"honorable","Graph database Redis module lineage; license verify in file"),
 ("ad-freiburg/qlever","search-rdf",None,"honorable","SPARQL/RDF search engine"),
 ("windmill-labs/windmill","workflow",None,"honorable","Workflow/script platform; license parts verify"),
 ("Infisical/infisical","security-secrets",None,"honorable","Secrets management platform; license parts verify"),
 ("mediar-ai/screenpipe","capture-ai",None,"honorable","Screen/audio capture AI memory"),
 ("microsoft/EconML","causal-ml",None,"honorable","Causal ML (pip artifact already U3-activated; repo source new)"),
 ("Physical-Intelligence/openpi","robotics-vla",None,"honorable","VLA robotics models; weights not taken LFS skipped"),
 ("Z3Prover/z3","solver",None,"honorable","Z3 SMT solver"),
 ("leanprover/lean4","theorem-prover",None,"honorable","Lean 4 theorem prover/language"),
 ("keycloak/keycloak","iam",None,"honorable","IAM/SSO server Apache"),
 ("oven-sh/bun","dev-runtime",None,"honorable","Bun JS runtime; custom license verify"),
 ("envoyproxy/envoy","network-proxy",None,"honorable","Envoy proxy huge monorepo"),
 ("apache/spark","data-engine",None,"honorable","Spark distributed analytics huge monorepo"),
]

MANUAL_STUDY = {
 "Skyvern-AI/skyvern": "AGPL-3.0 copyleft study-only",
 "typesense/typesense": "GPL-3.0 copyleft study-only",
 "unslothai/unsloth": "AGPL parts study-only (license mix; verify per-file)",
 "trufflesecurity/trufflehog": "AGPL copyleft study-only",
 "weaviate/weaviate": "enterprise parts excluded; verify per-file",
 "oven-sh/bun": "custom license verify before reuse",
 "windmill-labs/windmill": "license parts verify (EE excluded)",
 "Infisical/infisical": "license parts verify (EE excluded)",
 "FalkorDB/FalkorDB": "license verify (source-available parts possible)",
}

def save(results, failures, deferred, cumulative, free0, stopped):
    MANIFEST.write_text(json.dumps(dict(
        wave="deferred-downloads-wave-T014", date="2026-12-30",
        quarantined_only=True, registry_db_written=False,
        sizing_note="GitHub API unauth rate-limited 403 shared IP; actual shallow bytes measured sequentially; cap 8GiB floor 42GiB free",
        results=results, failures=failures, deferred=deferred,
        cumulative_bytes=cumulative, free_bytes_start=free0,
        free_bytes_after=shutil.disk_usage(Path.home()).free,
        stopped_reason=stopped), indent=1))

def main():
    free0 = shutil.disk_usage(Path.home()).free
    print(f"start freeGiB={free0/1024**3:.1f} batch={len(BATCH)}", flush=True)
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    results, failures, deferred, cumulative, stopped = [], [], [], 0, None
    for i, (repo, cat, score, group, why) in enumerate(BATCH):
        owner, name = repo.split("/", 1)
        dest = FRONTIER / f"{owner}-{name}"
        url = f"https://github.com/{repo}"
        dup = con.execute("select idx,name from records where lower(url)=lower(?) or lower(name)=lower(?)",
                          (url, repo)).fetchone()
        if dup:
            deferred.append(dict(repo=repo, group=group, reason=f"already in registry idx {dup[0]} {dup[1]}"))
            print(f"[{i}] {repo} DUP idx={dup[0]}", flush=True); continue
        free = shutil.disk_usage(Path.home()).free
        print(f"[{i}] {repo} freeGiB={free/1024**3:.1f} cumGiB={cumulative/1024**3:.2f}", flush=True)
        if free < MIN_FREE or cumulative >= MAX_CUMULATIVE:
            stopped = (f"guardrail before {repo}: free {free/1024**3:.1f}GiB "
                       f"(floor 42) cum {cumulative/1024**3:.2f}GiB (cap 8)")
            for repo2, cat2, sc2, g2, why2 in BATCH[i:]:
                deferred.append(dict(repo=repo2, group=g2, reason=stopped + "; exact shallow size not measured (API rate-limited), deferred to next wave"))
            print("STOP", stopped, flush=True); break
        status = None
        if (dest / ".git").exists() and head_of(dest):
            status = "already_present_skipped"
        elif dest.exists():
            failures.append(dict(repo=repo, group=group, status="fail",
                                 error="dest exists without .git HEAD — skipped"))
            continue
        else:
            env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_LFS_SKIP_SMUDGE="1")
            try:
                p = subprocess.run(["git","clone","--depth","1","--no-tags","--single-branch",
                                    url + ".git", str(dest)],
                                   capture_output=True, text=True, timeout=1800, env=env)
            except subprocess.TimeoutExpired:
                failures.append(dict(repo=repo, group=group, status="fail", error="clone timeout 1800s"))
                if dest.exists() and not head_of(dest):
                    shutil.rmtree(dest, ignore_errors=True)
                save(results, failures, deferred, cumulative, free0, stopped); continue
            if p.returncode != 0:
                err = ((p.stderr or p.stdout) or "")[-500:].strip()
                if dest.exists() and not head_of(dest):
                    shutil.rmtree(dest, ignore_errors=True)
                failures.append(dict(repo=repo, group=group, status="fail", error=err))
                print(f"  FAIL {err[:200]}", flush=True)
                save(results, failures, deferred, cumulative, free0, stopped); continue
            status = "downloaded"
        lic, lic_file = license_of(dest)
        if lic is None:
            lic = "NO LICENSE FILE FOUND"
        so, so_reason = study_only(lic)
        if repo in MANUAL_STUDY:
            so, so_reason = True, MANUAL_STUDY[repo]
        s = scan(dest)
        cumulative += s["bytes"]
        rec = dict(owner=owner, repo=name, full_repo=repo, url=url, score=score,
                   category=cat, group=group, why=why, license=lic, license_file=lic_file,
                   study_only=so, study_only_reason=so_reason,
                   size_mb=round(s["bytes"]/1e6, 1), bytes=s["bytes"], head=head_of(dest),
                   vet=dict(files_scanned=s["files_scanned"], flags=s["flags"],
                            install_hooks=s["install_hooks"]),
                   manifest_sha256=s["manifest_sha256"], file_count=s["file_count"],
                   path=str(dest), status=status)
        results.append(rec)
        f = s["flags"]
        print(f"  {status} lic={lic} study_only={so} MB={rec['size_mb']} "
              f"head={str(rec['head'])[:12]} vet={f.get('shell_exec')}/{f.get('eval')}/"
              f"{f.get('network')}/{f.get('credential_access')} cumGiB={cumulative/1024**3:.2f}", flush=True)
        save(results, failures, deferred, cumulative, free0, stopped)
    save(results, failures, deferred, cumulative, free0, stopped)
    free1 = shutil.disk_usage(Path.home()).free
    print(f"DONE downloaded={sum(1 for r in results if r['status']=='downloaded')} "
          f"present={sum(1 for r in results if r['status']!='downloaded')} "
          f"failures={len(failures)} deferred={len(deferred)} GiB={cumulative/1024**3:.2f} "
          f"freeGiB {free0/1024**3:.1f}->{free1/1024**3:.1f} stopped={stopped}", flush=True)

def process_one(item):
    repo, cat, score, group, why = item
    owner, name = repo.split("/", 1)
    dest = FRONTIER / f"{owner}-{name}"
    url = f"https://github.com/{repo}"
    if (dest / ".git").exists() and head_of(dest):
        status = "already_present_skipped"
    elif dest.exists():
        return ("fail", dict(repo=repo, group=group, status="fail",
                             error="dest exists without .git HEAD — skipped"))
    else:
        env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_LFS_SKIP_SMUDGE="1")
        try:
            p = subprocess.run(["git","clone","--depth","1","--no-tags","--single-branch",
                                url + ".git", str(dest)],
                               capture_output=True, text=True, timeout=1800, env=env)
        except subprocess.TimeoutExpired:
            if dest.exists() and not head_of(dest):
                shutil.rmtree(dest, ignore_errors=True)
            return ("fail", dict(repo=repo, group=group, status="fail", error="clone timeout 1800s"))
        if p.returncode != 0:
            err = ((p.stderr or p.stdout) or "")[-500:].strip()
            if dest.exists() and not head_of(dest):
                shutil.rmtree(dest, ignore_errors=True)
            return ("fail", dict(repo=repo, group=group, status="fail", error=err))
        status = "downloaded"
    lic, lic_file = license_of(dest)
    if lic is None:
        lic = "NO LICENSE FILE FOUND"
    so, so_reason = study_only(lic)
    if repo in MANUAL_STUDY:
        so, so_reason = True, MANUAL_STUDY[repo]
    s = scan(dest)
    rec = dict(owner=owner, repo=name, full_repo=repo, url=url, score=score,
               category=cat, group=group, why=why, license=lic, license_file=lic_file,
               study_only=so, study_only_reason=so_reason,
               size_mb=round(s["bytes"]/1e6, 1), bytes=s["bytes"], head=head_of(dest),
               vet=dict(files_scanned=s["files_scanned"], flags=s["flags"],
                        install_hooks=s["install_hooks"]),
               manifest_sha256=s["manifest_sha256"], file_count=s["file_count"],
               path=str(dest), status=status)
    return ("ok", rec)

def main_parallel():
    from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
    free0 = shutil.disk_usage(Path.home()).free
    print(f"start freeGiB={free0/1024**3:.1f} batch={len(BATCH)} parallel=4", flush=True)
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    queue, deferred = [], []
    for item in BATCH:
        repo = item[0]; url = f"https://github.com/{repo}"
        dup = con.execute("select idx,name from records where lower(url)=lower(?) or lower(name)=lower(?)",
                          (url, repo)).fetchone()
        if dup:
            deferred.append(dict(repo=repo, group=item[3], reason=f"already in registry idx {dup[0]} {dup[1]}"))
            print(f"{repo} DUP idx={dup[0]}", flush=True)
        else:
            queue.append(item)
    results, failures, cumulative, stopped = [], [], 0, None
    order = {item[0]: i for i, item in enumerate(BATCH)}
    with ThreadPoolExecutor(max_workers=4) as ex:
        pending = {}
        qi = 0
        while qi < len(queue) or pending:
            while qi < len(queue) and len(pending) < 4 and not stopped:
                free = shutil.disk_usage(Path.home()).free
                if free < MIN_FREE or cumulative >= MAX_CUMULATIVE:
                    stopped = (f"guardrail: free {free/1024**3:.1f}GiB (floor 42) "
                               f"cum {cumulative/1024**3:.2f}GiB (cap 8)")
                    for item in queue[qi:]:
                        deferred.append(dict(repo=item[0], group=item[3],
                            reason=stopped + "; exact shallow size not measured (API rate-limited), deferred to next wave"))
                    qi = len(queue)
                    print("STOP", stopped, flush=True)
                    break
                item = queue[qi]; qi += 1
                pending[ex.submit(process_one, item)] = item
            if not pending:
                break
            done, _ = wait(pending, return_when=FIRST_COMPLETED)
            for fut in done:
                item = pending.pop(fut)
                kind, rec = fut.result()
                if kind == "fail":
                    failures.append(rec); print(f"FAIL {rec['repo']} {rec['error'][:160]}", flush=True)
                else:
                    results.append(rec); cumulative += rec["bytes"]
                    f = rec["vet"]["flags"]
                    print(f"{rec['status']} {rec['full_repo']} lic={rec['license']} study_only={rec['study_only']} "
                          f"MB={rec['size_mb']} head={str(rec['head'])[:12]} "
                          f"vet={f.get('shell_exec')}/{f.get('eval')}/{f.get('network')}/{f.get('credential_access')} "
                          f"cumGiB={cumulative/1024**3:.2f} done={len(results)+len(failures)}/{len(queue)}", flush=True)
                results.sort(key=lambda r: order[r["full_repo"]])
                save(results, failures, deferred, cumulative, free0, stopped)
    results.sort(key=lambda r: order[r["full_repo"]])
    save(results, failures, deferred, cumulative, free0, stopped)
    free1 = shutil.disk_usage(Path.home()).free
    print(f"DONE downloaded={sum(1 for r in results if r['status']=='downloaded')} "
          f"present={sum(1 for r in results if r['status']!='downloaded')} "
          f"failures={len(failures)} deferred={len(deferred)} GiB={cumulative/1024**3:.2f} "
          f"freeGiB {free0/1024**3:.1f}->{free1/1024**3:.1f} stopped={stopped}", flush=True)

if __name__ == "__main__":
    main_parallel()
