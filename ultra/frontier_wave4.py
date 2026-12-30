#!/usr/bin/env python3
"""ULTRA Phase3 frontier wave 4: download-only (NO registry DB writes; parent
registers idx 9422+). 25 deferred repos from wave3 queue. Shallow clones,
quarantined, benefit order, large monorepos last, wave cap ~10GB, stop before
disk free <45G. Nothing executed/installed/imported. No keys."""
import json, os, re, shutil, subprocess, hashlib, time, urllib.request, urllib.error
from pathlib import Path

ROOT = Path.home() / "workspace/pocket-to-infinity"
FRONTIER = ROOT / "references/installed/frontier"
MANIFEST = ROOT / "ultra/phase3-frontier-wave4-manifest.json"
CAP = 10 * 1024**3
MIN_FREE = 45 * 1024**3
LARGE = {"StockSharp/StockSharp","apache/kafka","apache/flink","milvus-io/milvus",
         "redpanda-data/redpanda","supabase/supabase"}

# benefit order: trading/data small-medium, agents/memory/eval, large monorepos last
CANDS = [
 ("0b01/tectonicdb","tick-database","Tick/order-book time-series DB — Icarus market-data storage reference"),
 ("fasiondog/hikyuu","quant-framework","C++/Python quant trading framework — strategy/backtest reference"),
 ("ArroyoSystems/arroyo","stream-processing","Rust stream processing engine — real-time feature pipeline reference"),
 ("qdrant/qdrant","vector-database","Vector search engine — agent memory / retrieval candidate"),
 ("lancedb/lancedb","vector-database","Embedded vector DB (Lance format) — local retrieval candidate"),
 ("pocketbase/pocketbase","backend","Single-binary backend (DB/auth/realtime) — Pocket service reference"),
 ("surrealdb/surrealdb","database","Multi-model database — graph/document/relational reference"),
 ("timescale/timescaledb","timeseries-database","Postgres time-series extension — market-data storage reference"),
 ("apache/iceberg","table-format","Open table format — market-data lakehouse reference"),
 ("delta-io/delta","table-format","Delta Lake table format — data lakehouse reference"),
 ("dolthub/dolt","versioned-database","Git-versioned SQL database — versioned dataset reference"),
 ("fivetran/great_expectations","data-quality","Data validation framework — intake/data quality gates"),
 ("daytonaio/daytona","agent-sandbox","Dev/agent sandbox environments — agent execution isolation reference (basename collision vs Pocket 5381 plugin record, not repo)"),
 ("garrytan/gstack","agent-harness","Agent stack/harness — coding-agent workflow reference"),
 ("FoundationAgents/MetaGPT","multi-agent","Multi-agent software company framework — agent orchestration reference"),
 ("MemoriLabs/Memori","agent-memory","Agent memory layer — long-term memory candidate"),
 ("WecoAI/aideml","ml-agent","AI-driven ML engineering agent — AutoML/eval reference"),
 ("comet-ml/opik","llm-eval","LLM evaluation/observability — agent eval harness"),
 ("open-webui/open-webui","llm-ui","Self-hosted LLM web UI — local model interface reference"),
 ("StockSharp/StockSharp","trading-platform",".NET trading platform/connectors — trading infra reference (large)"),
 ("apache/kafka","streaming","Kafka event streaming — market-data bus reference (large)"),
 ("apache/flink","stream-processing","Flink stream processing — real-time pipeline reference (large)"),
 ("milvus-io/milvus","vector-database","Milvus vector database — retrieval at scale reference (large)"),
 ("redpanda-data/redpanda","streaming","Redpanda Kafka-compatible streaming — market-data bus reference (large)"),
 ("supabase/supabase","backend-platform","Supabase backend platform monorepo (basename collision vs Pocket 7239/8900 plugin/skill records, not repo) (large)"),
]

VET = {
 'shell_exec': r'\b(os\.system|subprocess\.(run|Popen|call)|child_process|execSync|spawnSync)\b',
 'eval': r'\b(eval\(|exec\(|pickle\.load|yaml\.load\()',
 'network': r'\b(requests\.(get|post)|urllib\.request|fetch\(|axios\.|http\.request)\b',
 'credential_access': r'(os\.environ|process\.env|getenv|\.aws/credentials|\.ssh/)',
 'install_hook': r'"(preinstall|postinstall|prepare)"\s*:',
}
VET_RE = {k: re.compile(v) for k, v in VET.items()}
SCAN_EXT = ('.py','.js','.ts','.tsx','.jsx','.sh','.json','.toml','.rs','.go','.cpp','.c','.h','.java','.rb','.yml','.yaml','.cs','.scala','.kt')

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
 (r'Timescale License','Timescale-TSL'),
 (r'Apache License\s*\n?\s*Version 2\.0','Apache-2.0'),
 (r'Mozilla Public License Version 2\.0','MPL-2.0'),
 (r'Eclipse Public License','EPL'),
 (r'BSD 3-Clause','BSD-3-Clause'), (r'BSD 2-Clause','BSD-2-Clause'),
 (r'\bMIT License\b','MIT'),
 (r'Permission is hereby granted, free of charge, to any person obtaining a copy','MIT'),
 (r'\bISC License\b','ISC'),
 (r'The Unlicense','Unlicense'), (r'Boost Software License','Boost-1.0'),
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
    names = []
    for n,_ in found:
        if n not in names: names.append(n)
    return ' + '.join(names) + ' (from LICENSE file)', ','.join(f for _,f in found)

def study_only(lic):
    if lic.startswith('NO LICENSE'): return True, 'no-license'
    if re.search(r'\b(AGPL|GPL|LGPL|MPL|EPL|SSPL)', lic): return True, 'copyleft'
    if re.search(r'(Elastic-2\.0|BSL-1\.1|Timescale-TSL|present_unclassified)', lic): return True, 'source-available/unclassified'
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
    git_bytes = 0
    for dp,_,fn in os.walk(path/'.git'):
        for f in fn:
            try: git_bytes += os.path.getsize(os.path.join(dp,f))
            except OSError: pass
    return dict(files_scanned=scanned, flags=flags, install_hooks=hooks,
                bytes=total+git_bytes, worktree_bytes=total, file_count=fc,
                manifest_sha256=hashlib.sha256(('\n'.join(sorted(lines))+'\n').encode()).hexdigest())

def api_size_kb(repo):
    """Full-repo size (KB) via unauthenticated GitHub API; None if unavailable.
    Shallow clone is normally <= this, so it's a conservative pre-check."""
    try:
        req = urllib.request.Request(f"https://api.github.com/repos/{repo}",
            headers={"Accept":"application/vnd.github+json","User-Agent":"pocket-frontier-wave4"})
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.load(r).get("size")
    except Exception as e:
        print(f"  api-size unavailable for {repo}: {e}", flush=True)
        return None

def main():
    free0 = shutil.disk_usage(Path.home()).free
    print(f"wave4 start freeGB={free0/1e9:.1f} cands={len(CANDS)} capGB={CAP/1e9:.0f} min_freeGB={MIN_FREE/1e9:.0f}", flush=True)
    results = []; cumulative = 0
    def save():
        MANIFEST.write_text(json.dumps(dict(
            wave=4, downloaded_only_no_registry_write=True,
            results=results, cumulative_bytes=cumulative,
            free_bytes_start=free0, free_bytes_now=shutil.disk_usage(Path.home()).free,
            cap_bytes=CAP, min_free_bytes=MIN_FREE), indent=1))
    for repo, cat, why in CANDS:
        url = f"https://github.com/{repo}"
        dest = FRONTIER / repo.replace('/','-')
        base = dict(repo=repo, owner=repo.split('/')[0], name=repo.split('/')[1],
                    url=url, category=cat, why=why, path=str(dest),
                    license=None, license_file=None, study_only=None,
                    study_only_reason=None, size_mb=None, bytes=None,
                    head=None, vet=None, manifest_sha256=None, file_count=None,
                    api_size_kb=None, status=None, reason=None)
        if (dest/'.git').exists() and head_of(dest):
            base.update(status='skipped', reason='already present in frontier (dedupe)')
            print(f"SKIP-PRESENT {repo}", flush=True)
            # still scan/license so parent can register if needed, but 0 added bytes
            lic, lf = license_of(dest)
            if lic is None: lic = 'NO LICENSE FILE FOUND — all rights reserved by default; study-only'
            so, sor = study_only(lic); s = scan(dest)
            base.update(license=lic, license_file=lf, study_only=so, study_only_reason=sor,
                        size_mb=round(s['bytes']/1e6,1), bytes=s['bytes'], head=head_of(dest),
                        vet=dict(files_scanned=s['files_scanned'], flags=s['flags'], install_hooks=s['install_hooks']),
                        manifest_sha256=s['manifest_sha256'], file_count=s['file_count'])
            results.append(base); save(); continue
        if dest.exists():
            base.update(status='skipped', reason='dest exists without .git HEAD — not overwritten')
            print(f"SKIP-EXISTS-NOGIT {repo}", flush=True); results.append(base); save(); continue
        free = shutil.disk_usage(Path.home()).free
        if free < MIN_FREE:
            base.update(status='skipped', reason=f'disk guardrail: free {free/1e9:.1f}GB < 45GB before clone')
            print(f"SKIP-DISK {repo} free={free/1e9:.1f}GB", flush=True); results.append(base); save(); continue
        if cumulative >= CAP:
            base.update(status='skipped', reason=f'wave cap reached: cumulative {cumulative/1e9:.2f}GB >= ~10GB')
            print(f"SKIP-CAP {repo} cum={cumulative/1e9:.2f}GB", flush=True); results.append(base); save(); continue
        kb = api_size_kb(repo); base['api_size_kb'] = kb
        est = kb*1024 if kb else None
        if est:
            print(f"  {repo} api_size={est/1e6:.0f}MB cum={cumulative/1e9:.2f}GB free={free/1e9:.1f}GB", flush=True)
            if cumulative + est > CAP:
                base.update(status='skipped', reason=f'would breach wave cap: cum {cumulative/1e9:.2f}GB + api-size est {est/1e9:.2f}GB > ~10GB')
                print(f"SKIP-CAP-EST {repo}", flush=True); results.append(base); save(); continue
            if free - est < MIN_FREE:
                base.update(status='skipped', reason=f'would breach disk floor: free {free/1e9:.1f}GB - est {est/1e9:.2f}GB < 45GB')
                print(f"SKIP-DISK-EST {repo}", flush=True); results.append(base); save(); continue
        env = dict(os.environ, GIT_TERMINAL_PROMPT='0', GIT_LFS_SKIP_SMUDGE='1')
        t0=time.time()
        try:
            p = subprocess.run(['git','clone','--depth','1','--no-tags','--single-branch',
                                url+'.git', str(dest)], capture_output=True, text=True,
                               timeout=900, env=env)
        except subprocess.TimeoutExpired:
            if dest.exists() and not head_of(dest): shutil.rmtree(dest, ignore_errors=True)
            base.update(status='failed', reason='clone timeout 900s (partial removed)')
            print(f"FAIL-TIMEOUT {repo}", flush=True); results.append(base); save(); continue
        if p.returncode != 0:
            err = ((p.stderr or p.stdout) or '')[-500:].strip()
            if dest.exists() and not head_of(dest): shutil.rmtree(dest, ignore_errors=True)
            base.update(status='failed', reason=err)
            print(f"FAIL {repo}: {err[-200:]}", flush=True); results.append(base); save(); continue
        lic, lf = license_of(dest)
        if lic is None: lic = 'NO LICENSE FILE FOUND — all rights reserved by default; study-only'
        so, sor = study_only(lic); s = scan(dest); cumulative += s['bytes']
        base.update(status='downloaded', license=lic, license_file=lf, study_only=so,
                    study_only_reason=sor, size_mb=round(s['bytes']/1e6,1), bytes=s['bytes'],
                    head=head_of(dest),
                    vet=dict(files_scanned=s['files_scanned'], flags=s['flags'], install_hooks=s['install_hooks']),
                    manifest_sha256=s['manifest_sha256'], file_count=s['file_count'])
        results.append(base); save()
        print(f"OK {repo} lic={lic} study={so}({sor}) MB={s['bytes']/1e6:.1f} files={s['file_count']} head={str(base['head'])[:12]} cumGB={cumulative/1e9:.2f} freeGB={shutil.disk_usage(Path.home()).free/1e9:.1f} {time.time()-t0:.0f}s", flush=True)
    free1 = shutil.disk_usage(Path.home()).free
    save()
    dl=[r for r in results if r['status']=='downloaded']
    print(f"DONE downloaded={len(dl)} skipped={sum(1 for r in results if r['status']=='skipped')} failed={sum(1 for r in results if r['status']=='failed')} GB={cumulative/1e9:.2f} freeGB {free0/1e9:.1f}->{free1/1e9:.1f}", flush=True)

if __name__ == '__main__':
    main()
