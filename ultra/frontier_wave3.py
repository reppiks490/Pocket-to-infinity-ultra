#!/usr/bin/env python3
"""ULTRA Phase3 frontier wave 3: shallow-clone ~30 highest-benefit 51+ candidates,
quarantine, hash-manifest + static vet scan, register in Pocket from idx 9377.
NOTHING downloaded is executed/installed/imported. No GitHub writes.
Selection: Icarus trading first, then agent harness/memory/eval; huge infra
monorepos (kafka/flink/milvus/supabase/redpanda/timescaledb/StockSharp/hikyuu)
deferred on disk/benefit. Dedupe vs catalog.sqlite by URL + repo name + basename
(supabase/daytona excluded: basename already in Pocket as plugin/skill)."""
import json, os, re, shutil, sqlite3, subprocess, hashlib, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path.home() / "workspace/pocket-to-infinity"
FRONTIER = ROOT / "references/installed/frontier"
REG = ROOT / "ultra/phase3-frontier-registry.jsonl"
MANIFEST = ROOT / "ultra/phase3-frontier-wave3-manifest.json"
DB = ROOT / "index/catalog.sqlite"
MAX_CUMULATIVE = 10 * 1024**3  # task guardrail: keep wave <=~10GB
MIN_FREE = 45 * 1024**3

# (repo, category, why) in benefit order; stars not re-read (no API), omitted
CANDS = [
 ("paperswithbacktest/awesome-systematic-trading","quant-index","Curated systematic-trading papers/code index — ASCENDANCY intake discovery map"),
 ("TA-Lib/ta-lib-python","trading-indicators","TA-Lib Python wrapper — canonical technical-indicator library for signal features"),
 ("PyPortfolio/PyPortfolioOpt","portfolio-risk","Portfolio optimization (mean-variance/HRP/Black-Litterman) — allocation/risk-gate math"),
 ("goldspanlabs/optopsy","options-backtest","Options strategy backtesting library — options expansion falsifier"),
 ("rgaveiga/optionlab","options-backtest","Options strategy evaluation/backtest engine — payoff/risk modelling"),
 ("jasonstrimpel/volatility-trading","options-volatility","Volatility trading book code — vol-surface/options research reference"),
 ("visualHFT/VisualHFT","hft-orderbook","HFT order-book visualisation/analytics — microstructure reference"),
 ("joaquinbejar/OrderBook-rs","hft-orderbook","Rust limit order book — low-latency book reconstruction reference"),
 ("Lumiwealth/lumibot","trading-engine","Python trading bot framework (backtest+live, options/stocks/crypto)"),
 ("pmxt-dev/pmxt","prediction-markets","Prediction-market trading API/library — new venue/data lane"),
 ("AI4Finance-Foundation/FinRobot","trading-agents","Financial LLM agent platform (FinGPT lineage) — agent research patterns"),
 ("edtechre/pybroker","backtesting","Python backtesting with ML/walk-forward — evaluator design reference"),
 ("666ghj/MiroFish","agent-simulation","Swarm/multi-agent prediction simulation — scenario/regime simulation pattern"),
 ("sansan0/TrendRadar","macro-intel","Trend/news radar monitoring — macro/sentiment intel feed pattern"),
 ("HKUDS/nanobot","agent-harness","Lightweight personal AI agent (HKUDS) — minimal harness reference"),
 ("headroomlabs-ai/headroom","agent-context","Context compression for agents — token/context efficiency layer"),
 ("google-gemini/gemini-cli","coding-agent","Google Gemini CLI coding agent — frontier coding-agent harness reference"),
 ("openai/codex","coding-agent","OpenAI Codex coding agent — frontier coding-agent harness reference"),
 ("anthropics/claude-code","coding-agent","Anthropic Claude Code — frontier coding-agent harness reference"),
 ("cline/cline","coding-agent","Cline autonomous coding agent — agent tool-use/planning patterns"),
 ("aaif-goose/goose","coding-agent","Goose extensible AI agent (MCP-native) — agent+MCP patterns"),
 ("langgenius/dify","agent-platform","Dify LLM app/agent workflow platform — workflow/RAG orchestration reference"),
 ("supermemoryai/supermemory","agent-memory","Supermemory memory/context engine — long-term agent memory candidate"),
 ("plastic-labs/honcho","agent-memory","Honcho user/agent memory & reasoning layer — memory architecture reference"),
 ("datalab-to/marker","document-ai","Marker PDF->markdown extraction — research-paper ingestion"),
 ("SakanaAI/AI-Scientist-v2","research-agent","AI Scientist v2 automated research — hypothesis/eval loop reference"),
 ("meilisearch/meilisearch","search","Meilisearch fast search engine — Pocket/intake corpus search candidate"),
 ("confident-ai/deepeval","eval","DeepEval LLM evaluation framework — agent/LLM eval harness"),
 ("gepa-ai/gepa","eval-optimization","GEPA reflective prompt/program evolution — optimizer for agent prompts/strategies"),
 ("SWE-bench/SWE-bench","eval","SWE-bench coding benchmark — canonical agent-eval harness/dataset code"),
]

VET = {
 'shell_exec': r'\b(os\.system|subprocess\.(run|Popen|call)|child_process|execSync|spawnSync)\b',
 'eval': r'\b(eval\(|exec\(|pickle\.load|yaml\.load\()',
 'network': r'\b(requests\.(get|post)|urllib\.request|fetch\(|axios\.|http\.request)\b',
 'credential_access': r'(os\.environ|process\.env|getenv|\.aws/credentials|\.ssh/)',
 'install_hook': r'"(preinstall|postinstall|prepare)"\s*:',
}
VET_RE = {k: re.compile(v) for k, v in VET.items()}
SCAN_EXT = ('.py','.js','.ts','.tsx','.jsx','.sh','.json','.toml','.rs','.go','.cpp','.c','.h','.java','.rb','.yml','.yaml')

def head_of(path):
    git = path / '.git'
    try:
        h = (git / 'HEAD').read_text().strip()
        if h.startswith('ref:'):
            ref = h[4:].strip(); f = git / ref
            if f.exists(): return f.read_text().strip()
            pr = git / 'packed-refs'
            if pr.exists():
                for line in pr.read_text(errors='ignore').splitlines():
                    if line.endswith(' ' + ref): return line.split()[0]
            return None
        return h
    except OSError:
        return None

CHECKS = [
 (r'GNU AFFERO GENERAL PUBLIC LICENSE\s*\n?\s*Version 3','AGPL-3.0'),
 (r'GNU LESSER GENERAL PUBLIC LICENSE\s*\n?\s*Version 3','LGPL-3.0'),
 (r'GNU LESSER GENERAL PUBLIC LICENSE\s*\n?\s*Version 2\.1','LGPL-2.1'),
 (r'GNU GENERAL PUBLIC LICENSE\s*\n?\s*Version 3','GPL-3.0'),
 (r'GNU GENERAL PUBLIC LICENSE\s*\n?\s*Version 2','GPL-2.0'),
 (r'Server Side Public License','SSPL-1.0'),
 (r'Elastic License 2\.0','Elastic-2.0'),
 (r'Business Source License','BSL-1.1'),
 (r'Apache License\s*\n?\s*Version 2\.0','Apache-2.0'),
 (r'Mozilla Public License Version 2\.0','MPL-2.0'),
 (r'Eclipse Public License','EPL'),
 (r'BSD 3-Clause','BSD-3-Clause'), (r'BSD 2-Clause','BSD-2-Clause'),
 (r'\bMIT License\b','MIT'),
 (r'Permission is hereby granted, free of charge, to any person obtaining a copy','MIT'),
 (r'\bISC License\b','ISC'),
 (r'The Unlicense','Unlicense'), (r'Boost Software License','BSL-1.0-boost'),
 (r'Python Software Foundation License','PSF-2.0'),
 (r'GNU AFFERO','AGPL'), (r'GNU GENERAL PUBLIC LICENSE','GPL'),
 (r'Apache License','Apache'),
]
def license_of(path):
    cands = [p for p in sorted(path.iterdir()) if p.is_file()
             and re.match(r'(?i)(LICENSE|LICENCE|COPYING)([-.].*)?$', p.name)]
    found = []
    for p in cands:
        t = p.read_text(errors='ignore')[:8000]
        name = None
        for pat, n in CHECKS:
            if re.search(pat, t): name = n; break
        if name is None:
            first = next((l.strip() for l in t.splitlines() if l.strip()), '')
            name = f'present_unclassified: {first[:80]}'
        found.append((name, p.name))
    if not found: return None, None
    # dual-license: join distinct names
    names = []
    for n,_ in found:
        if n not in names: names.append(n)
    return ' + '.join(names) + ' (from LICENSE file)', ','.join(f for _,f in found)

def study_only(lic):
    if lic.startswith('NO LICENSE'): return True, 'no-license'
    if re.search(r'\b(AGPL|GPL|LGPL|MPL|EPL|SSPL)', lic): return True, 'copyleft'
    if re.search(r'(Elastic-2\.0|BSL-1\.1|present_unclassified)', lic): return True, 'source-available/unclassified'
    return False, None

def scan(path):
    flags = {k:0 for k in VET}; scanned=0; hooks=[]; total=0; fc=0; lines=[]
    for dp, dn, fn in os.walk(path):
        dn[:] = [d for d in dn if d not in ('.git','node_modules','__pycache__')]
        for f in sorted(fn):
            fp = Path(dp)/f
            try:
                if fp.is_symlink():
                    lines.append(f"{fp.relative_to(path)}\0symlink\0{os.readlink(fp)}"); fc+=1; continue
                size = fp.stat().st_size
            except OSError: continue
            total += size; fc += 1; rel = str(fp.relative_to(path))
            h = hashlib.sha256()
            try:
                with open(fp,'rb') as fh:
                    for chunk in iter(lambda: fh.read(1<<20), b''): h.update(chunk)
            except OSError: continue
            lines.append(f"{rel}\0{size}\0{h.hexdigest()}")
            if f.endswith('.sh') or f in ('package.json','setup.py','Dockerfile') or 'hooks' in rel.split('/'):
                if len(hooks) < 20: hooks.append(rel)
            if not f.endswith(SCAN_EXT) or size > 512_000: continue
            try: txt = fp.read_text(errors='ignore')
            except OSError: continue
            scanned += 1
            for k, rx in VET_RE.items(): flags[k] += len(rx.findall(txt))
    git_bytes = sum(os.path.getsize(os.path.join(dp,f)) for dp,_,fn in os.walk(path/'.git')
                    for f in fn if os.path.exists(os.path.join(dp,f)))
    return dict(files_scanned=scanned, flags=flags, install_hooks=hooks,
                bytes=total+git_bytes, worktree_bytes=total, file_count=fc,
                manifest_sha256=hashlib.sha256(('\n'.join(sorted(lines))+'\n').encode()).hexdigest())

def clone_one(item):
    repo, cat, why = item
    url = f"https://github.com/{repo}"
    dest = FRONTIER / repo.replace('/','-')
    if (dest/'.git').exists() and head_of(dest):
        return repo, 'already_cloned', ''
    if dest.exists():
        return repo, 'fail', 'dest exists without .git HEAD — skipped'
    env = dict(os.environ, GIT_TERMINAL_PROMPT='0', GIT_LFS_SKIP_SMUDGE='1')
    try:
        p = subprocess.run(['git','clone','--depth','1','--no-tags','--single-branch',
                            url+'.git', str(dest)], capture_output=True, text=True,
                           timeout=900, env=env)
    except subprocess.TimeoutExpired:
        return repo, 'fail', 'clone timeout 900s'
    if p.returncode != 0:
        err = ((p.stderr or p.stdout) or '')[-500:].strip()
        if dest.exists() and not head_of(dest): shutil.rmtree(dest, ignore_errors=True)
        return repo, 'fail', err
    return repo, 'cloned', ''

def main():
    free0 = shutil.disk_usage(Path.home()).free
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    rows = con.execute("select idx,name,url from records").fetchall()
    total_before = len(rows); max_idx = con.execute("select max(idx) from records").fetchone()[0]
    con.close()
    urls = {(r[2] or '').lower().rstrip('/').removesuffix('.git') for r in rows}
    names = {(r[1] or '').lower() for r in rows}
    print(f"pocket_before={total_before} max_idx={max_idx} freeGB={free0/1e9:.1f} cands={len(CANDS)}", flush=True)
    assert total_before == 9376 and max_idx == 9376, "registry moved — abort, re-dedupe"
    failures = []; todo = []
    for item in CANDS:
        repo = item[0]; url = f"https://github.com/{repo}".lower(); base = repo.split('/')[1].lower()
        if url in urls or repo.lower() in names or base in names:
            failures.append(dict(repo=repo, error='DUPLICATE vs Pocket (url/name/basename) — skipped'))
            print(f"SKIP-DUP {repo}", flush=True)
        else:
            todo.append(item)
    if free0 < MIN_FREE:
        print("DISK GUARDRAIL STOP before clone", flush=True); return
    t0 = time.time(); clone_status = {}
    with ThreadPoolExecutor(max_workers=4) as ex:
        futs = {ex.submit(clone_one, it): it[0] for it in todo}
        for fut in as_completed(futs):
            repo, status, err = fut.result(); clone_status[repo] = (status, err)
            print(f"{status} {repo} {err[-160:] if err else ''} elapsed={time.time()-t0:.0f}s", flush=True)
            if '429' in err or 'rate limit' in err.lower():
                print("429 noted — no further provider retries in this wave", flush=True)
    results = []; cumulative = 0
    for i, (repo, cat, why) in enumerate(todo):
        status, err = clone_status[repo]
        if status == 'fail':
            failures.append(dict(repo=repo, error=err)); continue
        dest = FRONTIER / repo.replace('/','-')
        lic, lic_file = license_of(dest)
        if lic is None:
            lic = 'NO LICENSE FILE FOUND — all rights reserved by default; study-only'
        so, so_reason = study_only(lic)
        s = scan(dest); cumulative += s['bytes']
        rec = dict(rank=51+i, repo=repo, url=f"https://github.com/{repo}", path=str(dest),
                   head=head_of(dest), license=lic, license_file=lic_file,
                   study_only=so, study_only_reason=so_reason,
                   category=cat, why=why,
                   vet=dict(files_scanned=s['files_scanned'], flags=s['flags'],
                            install_hooks=s['install_hooks'], bytes=s['bytes']),
                   manifest_sha256=s['manifest_sha256'], file_count=s['file_count'],
                   bytes=s['bytes'], clone_status=status)
        results.append(rec)
        print(f"  {repo} lic={lic} study_only={so}({so_reason}) MB={s['bytes']/1e6:.1f} files={s['file_count']} head={str(rec['head'])[:12]} cumGB={cumulative/1e9:.2f}", flush=True)
        MANIFEST.write_text(json.dumps(dict(results=results, failures=failures,
            cumulative_bytes=cumulative, pocket_before=total_before, free_bytes_start=free0), indent=1))
        if cumulative > MAX_CUMULATIVE or shutil.disk_usage(Path.home()).free < MIN_FREE:
            print("DISK/CUMULATIVE GUARDRAIL — stopping registration of remainder", flush=True)
            failures.append(dict(repo='(remainder)', error='disk guardrail after scan'))
            break
    # register
    backup = ROOT/'ultra/catalog-pre-frontier-wave3-backup.sqlite'
    if not backup.exists(): shutil.copy2(DB, backup)
    con = sqlite3.connect(DB)
    cur_max = con.execute("select max(idx) from records").fetchone()[0]
    assert cur_max == 9376, f"registry moved during clone: max_idx={cur_max} — abort registration"
    next_idx = 9377; registered = []
    for rec in results:
        dup = con.execute("select idx from records where lower(url)=lower(?) or lower(name)=lower(?)",
                          (rec['url'], rec['repo'])).fetchone()
        if dup:
            rec['idx'] = dup[0]; rec['already_registered'] = True; registered.append(rec); continue
        idx = next_idx; next_idx += 1; rec['idx'] = idx
        desc = f"ULTRA Phase3 frontier wave3: {rec['why']}"
        if rec['study_only']:
            desc += f" | STUDY-ONLY ({rec['study_only_reason']}) — do not embed without license review"
        con.execute("INSERT INTO records VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (idx,'frontier',rec['repo'],desc,rec['category'],'',
             'quarantined; vet activation per-item after review; no execution in Phase3'
             + (f"; STUDY-ONLY {rec['study_only_reason']}" if rec['study_only'] else ''),
             rec['license'],rec['url'],rec['head'],
             'frontier quarantined wave3; shallow clone downloaded; not executed/installed'))
        vet_flags = json.dumps(dict(files_scanned=rec['vet']['files_scanned'], flags=rec['vet']['flags'],
            install_hooks=rec['vet']['install_hooks'], manifest_sha256=rec['manifest_sha256'],
            file_count=rec['file_count']))
        con.execute("INSERT OR REPLACE INTO invoke_registry VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (idx,'frontier',rec['repo'],'downloaded_shallow_clone',rec['path'],
             rec['url']+'.git',rec['license'],rec['bytes'],
             json.dumps([dict(type='repository', head=rec['head'])]),
             'downloaded_quarantined_pending_vet_activation',
             'vet-scan recorded; activation/execution per-item after review + deps/credentials as applicable'
             + (f"; STUDY-ONLY {rec['study_only_reason']}" if rec['study_only'] else ''), vet_flags))
        con.execute("INSERT OR REPLACE INTO ref_install VALUES (?,?,?,?,?)",
            (idx,'frontier_phase3_quarantined','downloaded_quarantined',
             json.dumps(rec['vet']['flags']),rec['manifest_sha256']))
        registered.append(rec)
    con.commit()
    total_after = con.execute("select count(*) from records").fetchone()[0]
    con.close()
    # append registry jsonl (skip repos already present there)
    existing = set()
    if REG.exists():
        for l in REG.read_text().splitlines():
            if l.strip():
                try: existing.add(json.loads(l)['repo'].lower())
                except Exception: pass
    with open(REG,'a') as fh:
        for rec in registered:
            if rec['repo'].lower() in existing: continue
            fh.write(json.dumps(dict(rank=rec['rank'], repo=rec['repo'], url=rec['url'],
                kind='frontier', category=rec['category'], score=None, stars=None,
                license=rec['license'], why=rec['why'],
                dedupe='NEW vs Pocket 9376 by repo URL + name + basename',
                status='downloaded_quarantined_pending_vet_activation',
                installed_path=rec['path'], head=rec['head'], bytes=rec['bytes'],
                manifest_sha256=rec['manifest_sha256'], vet_flags=rec['vet']['flags'],
                pocket_idx=rec['idx'], wave=3, study_only=rec['study_only'],
                study_only_reason=rec['study_only_reason']))+'\n')
    free1 = shutil.disk_usage(Path.home()).free
    MANIFEST.write_text(json.dumps(dict(results=registered, failures=failures,
        cumulative_bytes=cumulative, pocket_before=total_before, pocket_after=total_after,
        free_bytes_start=free0, free_bytes_after=free1), indent=1))
    print(f"DONE downloaded={len(registered)} failures={len(failures)} GB={cumulative/1e9:.2f} pocket {total_before}->{total_after} freeGB {free0/1e9:.1f}->{free1/1e9:.1f}", flush=True)

if __name__ == '__main__':
    main()
