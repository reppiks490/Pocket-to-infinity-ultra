#!/usr/bin/env python3
"""Download+install Pocket target classes: tool, plugin_lead, plugin, adapter, repository, workflow.
Downloads only; never executes downloaded code/hooks. Dedupe shared repos, symlink per record."""
import sqlite3, json, re, os, subprocess, hashlib, shutil, sys, time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = Path.home()/"workspace/pocket-to-infinity"
DB = ROOT/"index/catalog.sqlite"
INST = ROOT/"references/installed"
REPOS = INST/"_repos"
TARGETS = ['tool','plugin_lead','plugin','adapter','repository','workflow','skill','ecosystem','frontier','mcp','model','recipe']
ENV = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_CONFIG_NOSYSTEM="1")

def slug(s): return re.sub(r'[^A-Za-z0-9._-]+','-',s).strip('-')[:80] or 'item'
def gh_repo(u):
    m=re.match(r'https://github\.com/([^/]+)/([^/#?]+)',u or '')
    return f"{m.group(1)}/{m.group(2).removesuffix('.git')}" if m else None

def load():
    db=sqlite3.connect(DB); db.row_factory=sqlite3.Row
    return [dict(r) for r in db.execute(
        f"SELECT * FROM records WHERE kind IN ({','.join('?'*len(TARGETS))}) ORDER BY idx",TARGETS)]

def record_sources(r):
    """Return list of download jobs: dict(type, key, url, subpath)"""
    k=r['kind']; jobs=[]
    if k in ('repository','adapter','ecosystem','frontier','model','recipe'):
        g=gh_repo(r['url'])
        if g: jobs.append(dict(type='github',key=f'github.com/{g}',url=f'https://github.com/{g}.git',repo=g))
        elif r['url'] and 'huggingface.co/' in r['url']:
            m=re.match(r'https://huggingface\.co/([^/]+/[^/]+)',r['url'])
            if m: jobs.append(dict(type='hf',key=f'huggingface.co/{m.group(1)}',url=r['url'],repo=m.group(1)))
        elif r['url'] and 'projects.blender.org' in r['url']:
            jobs.append(dict(type='git',key='projects.blender.org/lab/blender_mcp',url='https://projects.blender.org/lab/blender_mcp.git',repo='lab/blender_mcp'))
        elif r['url'] and 'pypi.org' in r['url']:
            jobs.append(dict(type='pip',key='pypi/polars==2.2.0',url=r['url'],repo='polars==2.2.0'))
        elif r['url'] and 'cloud.comfy.org' in r['url']:
            jobs.append(dict(type='pip',key='pypi/comfy-cli+comfy-mcp',url=r['url'],repo='comfy-cli comfy-mcp'))
    elif k in ('plugin','skill','mcp'):
        p=r['route_or_input'] or ''; parts=p.split('/')
        if p.startswith('ICARUS-GITHUB-DOWNLOADS/') and len(parts)>=3:
            g='/'.join(parts[1:3]); jobs.append(dict(type='github',key=f'github.com/{g}',url=f'https://github.com/{g}.git',repo=g,subpath='/'.join(parts[3:])))
        elif p.startswith('ICARUS-EXTERNAL-GITHUB/source/') and len(parts)>=3:
            g=parts[2].replace('__','/',1); jobs.append(dict(type='github',key=f'github.com/{g}',url=f'https://github.com/{g}.git',repo=g,subpath='/'.join(parts[3:])))
        elif '/venvs/' in p:
            pkg='pyviz_comms' if 'pyviz_comms' in p else 'jupyterlab'
            jobs.append(dict(type='pip',key=f'pypi/{pkg}',url=f'https://pypi.org/project/{pkg}/',repo=pkg,subpath=p))
        elif k=='skill' and re.match(r'^[\w.-]+/[\w.-]+$',r['origin'] or ''):
            g=r['origin']; jobs.append(dict(type='github',key=f'github.com/{g}',url=f'https://github.com/{g}.git',repo=g,subpath=p))
    elif k=='workflow':
        src={'oh-my-codex':'Yeachan-Heo/oh-my-codex','oh-my-claudecode':'Yeachan-Heo/oh-my-claudecode','superpowers':'obra/superpowers'}.get(r['origin'])
        if src: jobs.append(dict(type='github',key=f'github.com/{src}',url=f'https://github.com/{src}.git',repo=src,subpath=r['requirements']))
    return jobs

def dir_size(p):
    tot=0
    for dp,dn,fn in os.walk(p):
        for f in fn:
            try: tot+=os.path.getsize(os.path.join(dp,f))
            except OSError: pass
    return tot

def clone(job):
    dest=REPOS/job['key']
    if (dest/'.git').exists():
        return {**job,'status':'already_present','path':str(dest),'bytes':dir_size(dest),
                'head':subprocess.run(['git','-C',str(dest),'rev-parse','HEAD'],capture_output=True,text=True).stdout.strip()}
    dest.parent.mkdir(parents=True,exist_ok=True)
    tmp=dest.with_name(dest.name+'.partial')
    if tmp.exists(): shutil.rmtree(tmp)
    for attempt in (1,2):
        p=subprocess.run(['git','clone','--depth','1','--no-tags',job['url'],str(tmp)],
                         capture_output=True,text=True,timeout=1800,env=ENV)
        if p.returncode==0:
            tmp.rename(dest)
            return {**job,'status':'downloaded_shallow_depth1_full_tree','path':str(dest),'bytes':dir_size(dest),
                    'head':subprocess.run(['git','-C',str(dest),'rev-parse','HEAD'],capture_output=True,text=True).stdout.strip()}
        err=(p.stderr or p.stdout)[-400:]
        if tmp.exists(): shutil.rmtree(tmp)
        if '429' in err or 'rate limit' in err.lower():
            return {**job,'status':'failed_rate_limited','error':err}
        time.sleep(3)
    return {**job,'status':'failed','error':err}

def pip_download(job):
    dest=REPOS/job['key']
    if dest.exists() and any(dest.iterdir()):
        return {**job,'status':'already_present','path':str(dest),'bytes':dir_size(dest)}
    dest.mkdir(parents=True,exist_ok=True)
    pkgs=job['repo'].split()
    p=subprocess.run([sys.executable,'-m','pip','download','--no-deps','-d',str(dest)]+pkgs,
                     capture_output=True,text=True,timeout=900,env=ENV)
    if p.returncode==0 and any(dest.iterdir()):
        return {**job,'status':'downloaded_package_no_deps','path':str(dest),'bytes':dir_size(dest),
                'files':sorted(f.name for f in dest.iterdir())}
    return {**job,'status':'failed','error':(p.stderr or p.stdout)[-400:]}

HF_WEIGHT_LIMIT=1_000_000_000
def hf_download(job):
    import urllib.request
    dest=REPOS/job['key']; dest.mkdir(parents=True,exist_ok=True)
    try:
        req=urllib.request.Request(f"https://huggingface.co/api/models/{job['repo']}?blobs=true",
                                   headers={'User-Agent':'muse-pocket-install'})
        meta=json.load(urllib.request.urlopen(req,timeout=60))
    except Exception as e:
        return {**job,'status':'failed','error':str(e)[:300]}
    (dest/'hf-api-metadata.json').write_text(json.dumps(meta,indent=1))
    total=sum(s.get('size') or 0 for s in meta.get('siblings',[]))
    full = total<=HF_WEIGHT_LIMIT and not meta.get('gated')
    got=[]; skipped=[]
    for s in meta.get('siblings',[]):
        name=s['rfilename']; size=s.get('size') or 0
        is_weight=bool(re.search(r'\.(safetensors|bin|pt|pth|gguf|onnx|ckpt)$',name)) or size>200_000_000
        if is_weight and not full:
            skipped.append(dict(file=name,bytes=size)); continue
        out=dest/name; out.parent.mkdir(parents=True,exist_ok=True)
        if out.exists() and out.stat().st_size==size:
            got.append(name); continue
        url=f"https://huggingface.co/{job['repo']}/resolve/main/{name}"
        try:
            req=urllib.request.Request(url,headers={'User-Agent':'muse-pocket-install'})
            with urllib.request.urlopen(req,timeout=600) as resp, open(out,'wb') as fh:
                shutil.copyfileobj(resp,fh,1024*1024)
            if size and out.stat().st_size!=size:
                skipped.append(dict(file=name,bytes=size,error=f'truncated {out.stat().st_size}')); out.unlink()
            else: got.append(name)
        except Exception as e:
            skipped.append(dict(file=name,bytes=size,error=str(e)[:200]))
    status='downloaded_full' if full and not skipped else 'downloaded_code_config_weights_excluded_disk_or_gate'
    return {**job,'status':status,'path':str(dest),'bytes':dir_size(dest),'hf_total_bytes':total,
            'gated':meta.get('gated'),'files_downloaded':len(got),'skipped':skipped}

def main():
    records=load()
    jobs={}
    for r in records:
        for j in record_sources(r): jobs[j['key']]=j
    print(f"records={len(records)} unique_download_jobs={len(jobs)}",flush=True)
    results={}
    def run(job):
        try:
            if job['type'] in ('github','git'): return clone(job)
            if job['type']=='pip': return pip_download(job)
            if job['type']=='hf': return hf_download(job)
        except Exception as e:
            return {**job,'status':'failed','error':str(e)[:400]}
    with ThreadPoolExecutor(max_workers=8) as ex:
        futs={ex.submit(run,j):j for j in jobs.values()}
        done=0
        for f in as_completed(futs):
            res=f.result(); results[res['key']]=res; done+=1
            if done%20==0 or res['status'].startswith('failed'):
                print(f"[{done}/{len(jobs)}] {res['key']} {res['status']} {res.get('bytes',0)/1e6:.1f}MB",flush=True)
    (INST/'download-jobs.json').parent.mkdir(parents=True,exist_ok=True)
    (INST/'download-jobs.json').write_text(json.dumps(results,indent=1))
    ok=sum(1 for v in results.values() if not v['status'].startswith('failed'))
    print(f"jobs ok={ok}/{len(results)} bytes={sum(v.get('bytes',0) for v in results.values())/1e9:.2f}GB",flush=True)
    for v in results.values():
        if v['status'].startswith('failed'): print('FAIL',v['key'],v.get('error','')[:200])

if __name__=='__main__': main()
