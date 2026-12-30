#!/usr/bin/env python3
"""New-horizons wave1: shallow-clone 15 repos beyond frontier, quarantine,
hash-manifest + static vet. NOTHING executed/installed/imported.
Registration is a separate step after frontier wave3 lands (its script
asserts max_idx==9376; registering first would abort it)."""
import json, os, shutil, sqlite3, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from frontier_wave3 import license_of, scan, head_of, study_only

ROOT = Path.home() / "workspace/pocket-to-infinity"
FRONTIER = ROOT / "references/installed/frontier"
MANIFEST = ROOT / "ultra/new-horizons-wave1-manifest.json"
DB = ROOT / "index/catalog.sqlite"
MAX_CUMULATIVE = 8 * 1024**3
MIN_FREE = 40 * 1024**3

# (repo, category, score, stars_dec2026_search, why)
BATCH = [
 ("openclaw/openclaw","agent-harness",97,397001,"Largest agent horizon not in Pocket: personal multi-channel assistant, skills/cron/memory/canvas — harness+skills ecosystem reference; prompt-injection vet before any use"),
 ("earendil-works/pi","agent-harness",94,130312,"Minimal extensible agent toolkit (unified LLM API, agent loop, TUI, coding CLI) — forkable harness core"),
 ("punkpeye/awesome-mcp-servers","mcp-index",92,99711,"Definitive MCP server directory (~100k stars) — discovery map for next MCP waves"),
 ("firecracker-microvm/firecracker","security-sandbox",91,38433,"AWS microVM monitor, ~125ms boot — strongest isolation primitive for untrusted agent/strategy code (defensive)"),
 ("agno-agi/agno","agent-framework",90,43611,"Proactive agent platform/AgentOS runtime, multimodal+memory — production agent patterns"),
 ("a2aproject/A2A","agent-protocol",90,27049,"Agent2Agent protocol (Linux Foundation): agent cards, task lifecycle — cross-framework agent interoperability for Icarus crew"),
 ("ComposioHQ/composio","mcp-tools",89,31721,"Integration layer for agents: 2,500+ toolkits, managed auth, tool search, sandboxed execution"),
 ("goldmansachs/gs-quant","quant",89,15350,"Goldman Sachs quant toolkit; offline gs_quant.timeseries risk/vol analytics usable without institutional Marquee credentials"),
 ("CopilotKit/CopilotKit","agent-ui",88,39442,"Frontend stack for agents + generative UI; makers of AG-UI protocol — human-in-the-loop surface for Icarus"),
 ("googleapis/mcp-toolbox","mcp",88,17375,"Google MCP Toolbox for Databases — controlled agent access to SQL databases"),
 ("EleutherAI/lm-evaluation-harness","research-eval",88,14780,"Standard few-shot LLM benchmark harness (hundreds of tasks) — model/agent eval discipline"),
 ("browserbase/stagehand","browser-agent",87,26427,"AI browser SDK act/extract/observe, deterministic+AI hybrid — web reach for agents"),
 ("feldera/feldera","data-incremental",87,2218,"Incremental computation engine (DBSP): arbitrary SQL views maintained from deltas only — unique streaming/feature engine; enterprise-flag parts excluded"),
 ("pst-group/pysystemtrade","quant-futures",87,3700,"Rob Carver systematic futures system: vol targeting, diversification, rolls, IB production — closest CTA reference for ES/NQ; GPL study-only"),
 ("tobymao/sqlglot","data-sql",80,9911,"No-dependency SQL parser/transpiler/optimizer across 30+ dialects — data-layer power tool, small"),
]

def clone_one(item):
    repo = item[0]; dest = FRONTIER / repo.replace('/','-')
    if (dest/'.git').exists() and head_of(dest): return repo,'already_cloned',''
    if dest.exists(): return repo,'fail','dest exists without .git HEAD — skipped'
    env = dict(os.environ, GIT_TERMINAL_PROMPT='0', GIT_LFS_SKIP_SMUDGE='1')
    try:
        p = subprocess.run(['git','clone','--depth','1','--no-tags','--single-branch',
                            f'https://github.com/{repo}.git', str(dest)],
                           capture_output=True, text=True, timeout=1200, env=env)
    except subprocess.TimeoutExpired:
        return repo,'fail','clone timeout 1200s'
    if p.returncode != 0:
        err = ((p.stderr or p.stdout) or '')[-500:].strip()
        if dest.exists() and not head_of(dest): shutil.rmtree(dest, ignore_errors=True)
        return repo,'fail',err
    return repo,'cloned',''

def main():
    free0 = shutil.disk_usage(Path.home()).free
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    rows = con.execute("select idx,name,url from records").fetchall(); con.close()
    urls = {(r[2] or '').lower().rstrip('/').removesuffix('.git') for r in rows}
    names = {(r[1] or '').lower() for r in rows}
    print(f"pocket={len(rows)} max_idx={max(r[0] for r in rows)} freeGB={free0/1e9:.1f} batch={len(BATCH)}", flush=True)
    failures=[]; todo=[]
    for item in BATCH:
        repo=item[0]
        if f"https://github.com/{repo}".lower() in urls or repo.lower() in names or repo.split('/')[1].lower() in names:
            failures.append(dict(repo=repo,error='DUPLICATE vs Pocket — skipped')); print(f"SKIP-DUP {repo}",flush=True)
        else: todo.append(item)
    if free0 < MIN_FREE: print("DISK GUARDRAIL STOP",flush=True); return
    t0=time.time(); status={}
    with ThreadPoolExecutor(max_workers=4) as ex:
        futs={ex.submit(clone_one,it):it[0] for it in todo}
        for fut in as_completed(futs):
            repo,st,err=fut.result(); status[repo]=(st,err)
            print(f"{st} {repo} {err[-160:] if err else ''} elapsed={time.time()-t0:.0f}s",flush=True)
    results=[]; cumulative=0
    for repo,cat,score,stars,why in todo:
        st,err=status[repo]
        if st=='fail': failures.append(dict(repo=repo,error=err)); continue
        dest=FRONTIER/repo.replace('/','-')
        lic,lic_file=license_of(dest)
        if lic is None: lic='NO LICENSE FILE FOUND — all rights reserved by default; study-only'
        so,so_reason=study_only(lic)
        s=scan(dest); cumulative+=s['bytes']
        rec=dict(repo=repo,url=f"https://github.com/{repo}",path=str(dest),head=head_of(dest),
                 license=lic,license_file=lic_file,study_only=so,study_only_reason=so_reason,
                 category=cat,score=score,stars=stars,why=why,clone_status=st,
                 vet=dict(files_scanned=s['files_scanned'],flags=s['flags'],
                          install_hooks=s['install_hooks'],bytes=s['bytes']),
                 manifest_sha256=s['manifest_sha256'],file_count=s['file_count'],bytes=s['bytes'])
        results.append(rec)
        print(f"  {repo} lic={lic} study_only={so}({so_reason}) MB={s['bytes']/1e6:.1f} files={s['file_count']} head={str(rec['head'])[:12]} cumGB={cumulative/1e9:.2f}",flush=True)
        MANIFEST.write_text(json.dumps(dict(results=results,failures=failures,
            cumulative_bytes=cumulative,pocket_before=len(rows),free_bytes_start=free0),indent=1))
        if cumulative>MAX_CUMULATIVE or shutil.disk_usage(Path.home()).free<MIN_FREE:
            print("CUMULATIVE/DISK GUARDRAIL — stop",flush=True); break
    free1=shutil.disk_usage(Path.home()).free
    MANIFEST.write_text(json.dumps(dict(results=results,failures=failures,
        cumulative_bytes=cumulative,pocket_before=len(rows),
        free_bytes_start=free0,free_bytes_after=free1),indent=1))
    print(f"DONE downloaded={len(results)} failures={len(failures)} GB={cumulative/1e9:.2f} freeGB {free0/1e9:.1f}->{free1/1e9:.1f}",flush=True)

if __name__=='__main__': main()
