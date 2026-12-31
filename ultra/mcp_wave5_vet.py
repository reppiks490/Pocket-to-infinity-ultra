#!/usr/bin/env python3
"""Wave5 activation static vet of newly downloaded batch. NO execution:
read-only file scan (names, manifests, README key envs, pattern counts).
Smokes NOT run: wave4 execution-risk fresh-approval demand still open;
relay exact question. Verdicts STATIC_ONLY/STUDY_ONLY/BLOCKED_KEY/FAIL."""
import json, re, sqlite3
from pathlib import Path
ROOT = Path.home()/"workspace/pocket-to-infinity"
DL = json.load(open(ROOT/'ultra/mcp-wave5-downloads.json'))
con = sqlite3.connect(f"file:{ROOT/'index/catalog.sqlite'}?mode=ro", uri=True)
lic_by_idx = {i:l for i,l in con.execute("select idx,license from records")}
con.close()
COPY = ('GPL','AGPL','LGPL','MPL','EPL','CC-BY-SA','EUPL','CDDL','POLYFORM','ELASTIC','FSL','BUSL','NOT OSS','COMMUNITY LICENSE','PRODUCTS-ONLY','SOURCE-AVAILABLE','NONCOMMERCIAL')
PATTERNS = dict(eval=r'\beval\s*\(|exec\s*\(', shell_exec=r'subprocess|child_process|os\.system|shell\s*=\s*True',
    network=r'requests\.|httpx|urllib|fetch\(|axios', cred_env=r'[A-Z_]*(API_KEY|TOKEN|SECRET|PASSWORD)[A-Z_]*',
    install_hook=r'"(pre|post)install"\s*:')
MANIFESTS = {'package.json','pyproject.toml','setup.py','requirements.txt','Cargo.toml','go.mod','pom.xml','build.gradle','composer.json','Gemfile'}
repos = []; counts = {}
for name, (path, byts, note) in DL['downloads'].items():
    if not path: continue
    idx = DL['download_idx'].get(name); lic = str(lic_by_idx.get(idx) or '')
    root = Path(path); manifests = []; pat = {}; key_envs = set(); nfiles = 0
    for f in root.rglob('*'):
        if '.git' in f.parts or not f.is_file(): continue
        nfiles += 1
        rel = str(f.relative_to(root))
        if f.name in MANIFESTS and len(rel.split('/')) <= 3: manifests.append(rel)
        if f.suffix.lower() in ('.py','.js','.ts','.mjs','.cjs','.json','.toml','.md','.txt','.sh','.go','.rs') and f.stat().st_size < 2_000_000:
            try: t = f.read_text(errors='ignore')
            except Exception: continue
            for k, rx in PATTERNS.items():
                c = len(re.findall(rx, t))
                if c: pat[k] = pat.get(k, 0) + c
            if f.name.lower().startswith('readme'):
                key_envs |= set(re.findall(r'\b[A-Z][A-Z0-9_]*(?:API_KEY|_TOKEN|_SECRET)\b', t))
    study = any(c in lic.upper() for c in COPY)
    if study: verdict, blocker = 'STUDY_ONLY', f'{lic} copyleft/restrictive study-only'
    elif not manifests: verdict, blocker = 'FAIL', 'no package manifest found (not an installable server?)'
    elif key_envs and pat.get('cred_env', 0) > 20: verdict, blocker = 'BLOCKED_KEY', f"key envs in README: {sorted(key_envs)[:6]}"
    else: verdict, blocker = 'STATIC_ONLY', 'static vet only; smoke pending fresh approval (wave4 question)'
    counts[verdict] = counts.get(verdict, 0) + 1
    repos.append(dict(full_name=name, idx=idx, license=lic, verdict=verdict, blocker=blocker,
        bytes=byts, files=nfiles, manifests=manifests[:12], pattern_counts=pat,
        readme_key_envs=sorted(key_envs)[:12]))
    print(name, idx, lic, verdict, manifests[:3], pat, flush=True)
out = dict(lane='C-vet', wave='mcp-wave5', date='2026-12-30', pass_count=0,
    smoke_status='STOPPED: no execution; wave4 execution-risk fresh-approval demand still open, no fresh approval in wave5 task. PASS=0 honest.',
    approval_question=("Do you approve running sandboxed offline MCP initialize/tools-list smokes "
        "(isolated venv on home disk / node --ignore-scripts, wheel-only pip, scrubbed env with no API keys, "
        "no network or real service calls) for the STATIC_ONLY candidates in ultra/mcp-wave5-vet.json "
        "(plus wave4's open-webui/mcpo, dembrandt/dembrandt, lauriewired/ghidramcp, mobile-next/mobile-mcp), "
        "knowing this downloaded content failed an execution-risk check and can run code during processing?"),
    counts=counts, repos=repos)
json.dump(out, open(ROOT/'ultra/mcp-wave5-vet.json','w'), indent=1)
print(counts, 'WROTE ultra/mcp-wave5-vet.json')
