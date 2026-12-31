#!/usr/bin/env python3
"""Wave8 lane D static vet of wave7 68 downloads. TEXT ONLY: reads file
names + manifest text, executes/imports nothing from downloaded trees.
Smoke execution halted pending fresh approval after execution-risk stop;
this produces smoke queue order + entrypoint candidates."""
import json, os, re
from pathlib import Path
ROOT=Path.home()/"workspace/pocket-to-infinity"
A=json.load(open(ROOT/'ultra/mcp-wave7-downloads.json')); C=json.load(open(ROOT/'ultra/mcp-wave7-solo.json'))
items=[]
for d in A['downloads']:
    if d.get('path'): items.append(dict(idx=d['idx'],repo=d['repo'],path=d['path'],bytes=d['size'],license=d.get('license'),study_only=bool(d.get('study_only'))))
for e in C['entries']:
    if e['status']=='downloaded_quarantined': items.append(dict(idx=e['idx'],repo=e['repo'],path=e['path'],bytes=e['actual_bytes'],license=e.get('license'),study_only=bool(e.get('study_only'))))
assert len(items)==68, len(items)
SKIP={'.git','node_modules','.venv','venv','__pycache__','target','dist-packages'}
PAT={'eval_exec':r'\b(eval|exec)\s*\(','subprocess':r'\b(subprocess|child_process|os\.system|Popen)\b',
 'network':r'\b(requests\.|httpx\.|urllib|fetch\(|axios|socket\.)','key_env':r'\b[A-Z_]*(API_KEY|SECRET|TOKEN|PASSWORD)\b',
 'mcp_server':r'(FastMCP|McpServer|StdioServerTransport|mcp\.server|@modelcontextprotocol|tools/list|list_tools)'}
for it in items:
    p=Path(it['path']); files=[]; ext={}
    for dp,dn,fn in os.walk(p):
        dn[:]=[d for d in dn if d not in SKIP]
        for f in fn:
            fp=Path(dp)/f; rel=str(fp.relative_to(p)); files.append(rel)
            ext[fp.suffix.lower()]=ext.get(fp.suffix.lower(),0)+1
        if len(files)>20000: break
    it['file_count_capped']=len(files)
    it['top_ext']=sorted(ext.items(),key=lambda x:-x[1])[:6]
    manifests=[f for f in files if Path(f).name in ('pyproject.toml','package.json','Cargo.toml','go.mod','requirements.txt','setup.py','Dockerfile','smithery.yaml','server.json','mcp.json') and len(Path(f).parts)<=3]
    it['manifests']=manifests[:12]
    entries=[f for f in files if re.search(r'(^|/)(server|main|index|__main__|app|cli)\.(py|js|ts|mjs)$',f) and len(Path(f).parts)<=4]
    dist=[f for f in files if f.startswith('dist/') and f.endswith(('.js','.mjs'))]
    it['entry_candidates']=(dist[:3]+entries[:8])
    # text scan bounded: code files <=200KB, first 400
    counts={k:0 for k in PAT}; scanned=0
    for rel in files:
        if scanned>=400: break
        if Path(rel).suffix.lower() not in ('.py','.js','.ts','.mjs','.go','.rs','.json','.toml','.yaml','.yml'): continue
        fp=p/rel
        try:
            if fp.stat().st_size>200_000: continue
            txt=fp.read_text(errors='ignore')
        except Exception: continue
        scanned+=1
        for k,pat in PAT.items():
            if re.search(pat,txt): counts[k]+=1
    it['scan_files']=scanned; it['pattern_file_counts']=counts
    lang='python' if any(m.endswith(('pyproject.toml','requirements.txt','setup.py')) for m in manifests) else \
         'node' if any(m.endswith('package.json') for m in manifests) else \
         'rust' if any(m.endswith('Cargo.toml') for m in manifests) else \
         'go' if any(m.endswith('go.mod') for m in manifests) else 'other'
    it['lang_guess']=lang
    if it['study_only']: verdict='study_only_no_flip'
    elif counts['mcp_server']==0: verdict='static_no_mcp_server_found'
    elif lang in ('rust','go'): verdict='static_no_toolchain_smoke_queue'
    elif not it['entry_candidates']: verdict='static_no_entry_candidate'
    else: verdict='smoke_queue'
    it['static_verdict']=verdict
items.sort(key=lambda x:(x['static_verdict']!='smoke_queue',x['bytes']))
from collections import Counter
res=dict(wave=8,lane='D-static-vet',date='2026-12-31',total=68,
 verdicts=dict(Counter(i['static_verdict'] for i in items)),
 langs=dict(Counter(i['lang_guess'] for i in items)),
 study_only=sum(1 for i in items if i['study_only']),
 smoke_executed=False,
 smoke_blocker='execution-risk stop on wave8 download launch; sandboxed offline smokes + PASS flips pending fresh explicit Dà approval naming downloaded-code execution',
 items=items)
json.dump(res,open(ROOT/'ultra/mcp-wave8-vet.json','w'),indent=1)
print(json.dumps({k:res[k] for k in ('total','verdicts','langs','study_only')},indent=1))
for i in items:
    if i['static_verdict']=='smoke_queue': print('QUEUE',i['idx'],i['repo'],i['lang_guess'],i['bytes'],i['entry_candidates'][:3],i['pattern_file_counts'])
