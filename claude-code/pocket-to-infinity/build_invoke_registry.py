#!/usr/bin/env python3
"""Build per-record installed dirs + invoke registry + vet scan for ALL Pocket reference classes.
No downloaded code is executed here. Smoke tests are separate/sandboxed."""
import sqlite3, json, re, os, hashlib, shutil
from pathlib import Path
import importlib.util
spec=importlib.util.spec_from_file_location("inst", Path(__file__).parent/"install_target_classes.py")
inst=importlib.util.module_from_spec(spec); spec.loader.exec_module(inst)

ROOT=Path.home()/"workspace/pocket-to-infinity"
INST=ROOT/"references/installed"; REPOS=INST/"_repos"
jobs=json.loads((INST/"download-jobs.json").read_text()) if (INST/"download-jobs.json").exists() else {}
toolmap=json.loads((ROOT/"references/tool-lead-invoke-map.json").read_text()) if (ROOT/"references/tool-lead-invoke-map.json").exists() else {}

# --- vet scan per downloaded repo (static, sampled file types) ---
VET_PATTERNS={
 'shell_exec':r'\b(os\.system|subprocess\.(run|Popen|call)|child_process|execSync|spawnSync)\b',
 'eval':r'\b(eval\(|exec\(|pickle\.load|yaml\.load\()',
 'network':r'\b(requests\.(get|post)|urllib\.request|fetch\(|axios\.|http\.request)\b',
 'credential_access':r'(os\.environ|process\.env|getenv|\.aws/credentials|\.ssh/)',
 'install_hook':r'"(preinstall|postinstall|prepare)"\s*:',
}
def vet_repo(path):
    flags={k:0 for k in VET_PATTERNS}; scanned=0; hooks=[]
    for dp,dn,fn in os.walk(path):
        dn[:]=[d for d in dn if d not in ('.git','node_modules','__pycache__','vendor','testdata','fixtures','data','datasets')]
        if scanned>3000: break
        for f in fn:
            if f in ('package.json','setup.py','pyproject.toml') and 'hook' not in str(flags):
                pass
            if not f.endswith(('.py','.js','.ts','.sh','.json','.toml')): continue
            fp=os.path.join(dp,f)
            try:
                if os.path.getsize(fp)>300_000: continue
                txt=open(fp,errors='ignore').read()
            except OSError: continue
            scanned+=1
            for k,pat in VET_PATTERNS.items():
                if re.search(pat,txt): flags[k]+=1
            if f=='package.json' and re.search(VET_PATTERNS['install_hook'],txt):
                hooks.append(os.path.relpath(fp,path))
    return dict(files_scanned=scanned,flags=flags,install_hooks=hooks[:10])

def entrypoints(path):
    eps=[]
    p=Path(path)
    pj=p/'package.json'
    if pj.exists():
        try:
            d=json.loads(pj.read_text(errors='ignore'))
            if d.get('bin'): eps.append(dict(type='node_cli',bin=d['bin']))
            if d.get('main'): eps.append(dict(type='node_module',main=d['main']))
        except Exception: pass
    pp=p/'pyproject.toml'
    if pp.exists():
        txt=pp.read_text(errors='ignore')
        m=re.search(r'\[project\.scripts\](.*?)(?:\n\[|\Z)',txt,re.S)
        if m: eps.append(dict(type='python_cli',scripts=re.findall(r'^([\w.-]+)\s*=',m.group(1),re.M)))
        if '[project]' in txt: eps.append(dict(type='python_package'))
    if (p/'setup.py').exists(): eps.append(dict(type='python_package_setup_py'))
    if (p/'Cargo.toml').exists(): eps.append(dict(type='rust_cargo'))
    if (p/'go.mod').exists(): eps.append(dict(type='go_module'))
    for name in ('mcp.json','.mcp.json','plugin.json','.claude-plugin/plugin.json','.codex-plugin/plugin.json'):
        if (p/name).exists(): eps.append(dict(type='mcp_or_plugin_manifest',file=name))
    if list(p.glob('skills/*/SKILL.md'))[:1]: eps.append(dict(type='skills',count=len(list(p.glob('skills/*/SKILL.md')))))
    return eps

def license_of(path):
    for n in ('LICENSE','LICENSE.md','LICENSE.txt','LICENCE','COPYING'):
        f=Path(path)/n
        if f.exists():
            t=f.read_text(errors='ignore')[:2000]
            for pat,name in [(r'Apache License','Apache-2.0'),(r'MIT License','MIT'),(r'GNU GENERAL PUBLIC LICENSE','GPL'),
                             (r'GNU AFFERO','AGPL'),(r'BSD 3-Clause','BSD-3-Clause'),(r'BSD 2-Clause','BSD-2-Clause'),
                             (r'Mozilla Public License','MPL-2.0'),(r'ISC License','ISC')]:
                if re.search(pat,t): return name
            return 'present_unclassified'
    return None

def main():
    records=inst.load()
    # vet+entrypoints once per job
    job_info={}
    for key,job in jobs.items():
        path=job.get('path')
        info=dict(status=job['status'],bytes=job.get('bytes',0),head=job.get('head'))
        if path and Path(path).exists() and not job['status'].startswith('failed'):
            info['vet']=vet_repo(path); info['entrypoints']=entrypoints(path)
            info['license_detected']=license_of(path)
        job_info[key]=info
    (INST/'job-vet-entrypoints.json').write_text(json.dumps(job_info,indent=1))

    # tool gateway map
    gw={}
    for g in toolmap.get('tools_by_gateway',[]):
        gw[g.get('route') or g.get('route_or_input')]=g
    leads={l['idx']:l for l in toolmap.get('leads_summary',{}).get('leads',[]) if isinstance(l,dict) and 'idx' in l}

    db=sqlite3.connect(ROOT/'index/catalog.sqlite')
    db.execute("DROP TABLE IF EXISTS invoke_registry")
    db.execute("""CREATE TABLE invoke_registry(idx INTEGER PRIMARY KEY,kind TEXT,name TEXT,
      download_status TEXT,installed_path TEXT,source TEXT,license TEXT,bytes INTEGER,
      entrypoint TEXT,invoke_status TEXT,blocker TEXT,vet_flags TEXT)""")
    manifest=[]
    for r in records:
        kind=r['kind']; srcs=inst.record_sources(r)
        rec_dir=INST/kind/f"{r['idx']}-{inst.slug(r['name'])}"
        rec_dir.mkdir(parents=True,exist_ok=True)
        (rec_dir/'record.json').write_text(json.dumps(r,indent=1))
        dl_status='metadata_only'; source=None; nbytes=0; entry=None; invoke='metadata_only_no_real_thing'; blocker=None; vet=None; lic=r['license']
        if srcs:
            j=srcs[0]; job=jobs.get(j['key'],{}); info=job_info.get(j['key'],{})
            source=j.get('url'); nbytes=job.get('bytes',0); vet=info.get('vet'); lic=lic or info.get('license_detected')
            entry=json.dumps(info.get('entrypoints',[]))
            if job and not job['status'].startswith('failed'):
                dl_status=job['status']
                # symlink to shared download
                link=rec_dir/'download'
                if link.is_symlink() or link.exists():
                    if link.is_symlink(): link.unlink()
                if not link.exists() and job.get('path'):
                    try: link.symlink_to(job['path'])
                    except OSError: pass
                if j.get('subpath'):
                    (rec_dir/'artifact-subpath.txt').write_text(str(j['subpath']))
                invoke='downloaded_quarantined_pending_vet_activation'
                blocker='vet-scan recorded; activation/execution per-item after review + deps/credentials as applicable'
                if 'weights_excluded' in job['status']:
                    invoke='partial_weights_excluded'; blocker=f"weights excluded: HF total {job.get('hf_total_bytes',0)/1e9:.1f}GB gated={job.get('gated')}; fetch: hf download {j.get('repo')}"
            else:
                dl_status='download_failed'; invoke='blocked_download_failed'; blocker=(job.get('error') or 'no job result')[:300]
        elif kind=='tool':
            g=gw.get(r['route_or_input'],{})
            cat=g.get('category','unknown'); invoke=cat; blocker=g.get('blocker') or g.get('implementation')
            dl_status='metadata_only_host_gateway_definition'
        elif kind=='plugin_lead':
            l=leads.get(r['idx'],{})
            invoke=l.get('category','platform_only_or_unknown'); blocker=l.get('blocker') or l.get('implementation')
            dl_status='metadata_only_directory_lead'
        elif kind=='adapter' and r['name']=='Pocket to Infinity local MCP':
            dl_status='already_local'; invoke='invocable_now'; blocker=None; source='app/MCPLaunch.py'
        elif kind=='skill':
            dl_status='metadata_only_skill_snapshot'; invoke='metadata_only_no_source_repo'
            blocker=f"origin={r['origin']} status={r['status']}; no repo path in catalog"
        manifest.append(dict(idx=r['idx'],kind=kind,name=r['name'],download_status=dl_status,
            installed_path=str(rec_dir),source=source,license=lic,bytes=nbytes,invoke_status=invoke,blocker=blocker))
        db.execute("INSERT INTO invoke_registry VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (r['idx'],kind,r['name'],dl_status,str(rec_dir),source,lic,nbytes,entry,invoke,blocker,
             json.dumps(vet) if vet else None))
    db.commit(); db.close()
    with open(INST/'manifest.jsonl','w') as fh:
        for m in manifest: fh.write(json.dumps(m)+'\n')
    # SHA256SUMS for manifest + job file (repo trees hashed via git HEAD / file lists in job info)
    lines=[]
    for f in ('manifest.jsonl','download-jobs.json','job-vet-entrypoints.json'):
        fp=INST/f
        if fp.exists(): lines.append(f"{hashlib.sha256(fp.read_bytes()).hexdigest()}  {f}")
    (INST/'SHA256SUMS.txt').write_text('\n'.join(lines)+'\n')
    print(f"registry rows={len(manifest)}")
    from collections import Counter
    for kind in sorted(set(m['kind'] for m in manifest)):
        ms=[m for m in manifest if m['kind']==kind]
        print(kind,len(ms),Counter(m['invoke_status'] for m in ms).most_common())

if __name__=='__main__': main()
