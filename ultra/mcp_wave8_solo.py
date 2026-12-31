#!/usr/bin/env python3
"""Wave8 lane C solo retry: Aria-Icons + msp-skills + biomcp.
NOT RUN 2026-12-31: execution-risk stop; needs fresh Dà approval.
Method on resume: codeload tarball (full tree, faster for many-small-files)
via default branch from git ls-remote --symref, fallback partial-clone
--filter=blob:none + checkout, fallback depth-1 clone 1800s. Quarantined,
hooks n/a, nothing executed, per-repo cap 2.5GB, batch 6GB, disk floor 40GiB."""
import json, os, shutil, sqlite3, subprocess, tarfile
from pathlib import Path
ROOT=Path.home()/"workspace/pocket-to-infinity"; DL=ROOT/"references/downloads"
OUT=ROOT/"ultra/mcp-wave8-solo.json"; CAP=6_000_000_000; PER=2_500_000_000
FLOOR=40*1024**3
POOL=[dict(repo="LeulAria/Aria-Icons",stars=119,api_size_kb=1088301,license=None),
      dict(repo="Servosity/msp-skills",stars=108,api_size_kb=1064518,license=None),
      dict(repo="genomoncology/biomcp",stars=None,api_size_kb=None,license=None,known_actual=433305534)]
con=sqlite3.connect(f"file:{ROOT/'index/catalog.sqlite'}?mode=ro",uri=True)
idx={}
for i,name,url,lic in con.execute("select idx,name,url,license from records"):
    u=str(url or '').lower().rstrip('/').removesuffix('.git')
    if u.startswith('https://github.com/'): idx[u[19:]]=(i,lic)
    if name and '/' in name: idx.setdefault(name.lower(),(i,lic))
con.close()
def dbytes(p): return sum(f.stat().st_size for f in p.rglob('*') if f.is_file())
total=0; entries=[]
for p in POOL:
    p['idx'],reglic=idx.get(p['repo'].lower(),(None,None)); p['license']=p['license'] or reglic
    dest=DL/p['repo'].replace('/','-'); p['path']=str(dest)
    if dest.exists() and any(dest.iterdir()):
        p.update(status='already_present',actual_bytes=dbytes(dest)); total+=p['actual_bytes']; entries.append(p); continue
    if shutil.disk_usage(ROOT).free<=FLOOR:
        p.update(status='deferred_disk_floor',actual_bytes=0); entries.append(p); continue
    method=None; err=''
    # 1) tarball
    try:
        ls=subprocess.run(['git','ls-remote','--symref',f"https://github.com/{p['repo']}",'HEAD'],
                          capture_output=True,text=True,timeout=120,env=dict(os.environ,GIT_TERMINAL_PROMPT='0'))
        branch='main'
        for line in ls.stdout.splitlines():
            if line.startswith('ref: refs/heads/'): branch=line.split()[1].removeprefix('refs/heads/')
        p['default_branch']=branch
        tar=DL/(p['repo'].replace('/','-')+'.tar.gz')
        r=subprocess.run(['curl','-L','--fail','--max-time','1500','-o',str(tar),
                          f"https://codeload.github.com/{p['repo']}/tar.gz/refs/heads/{branch}"],
                         capture_output=True,text=True,timeout=1560)
        if r.returncode==0 and tar.exists() and tar.stat().st_size>0:
            dest.mkdir(parents=True,exist_ok=True)
            with tarfile.open(tar) as tf:
                members=tf.getmembers(); top=members[0].name.split('/')[0]+'/'
                for m in members:
                    if m.name.startswith(top): m.name=m.name[len(top):]
                    if m.name: tf.extract(m,dest,filter='data')
            tar.unlink(); method='codeload_tarball'
        else:
            err=f"tarball rc={r.returncode} {r.stderr[-200:]}"; tar.unlink(missing_ok=True)
    except Exception as e:
        err=f"tarball {e}"
    # 2) partial-clone fallback
    if not method:
        shutil.rmtree(dest,ignore_errors=True)
        try:
            r=subprocess.run(['git','-c','core.hooksPath=/dev/null','clone','--depth','1','--no-tags',
                              '--single-branch','--filter=blob:none',f"https://github.com/{p['repo']}",str(dest)],
                             capture_output=True,text=True,timeout=1800,
                             env=dict(os.environ,GIT_LFS_SKIP_SMUDGE='1',GIT_TERMINAL_PROMPT='0'))
            if r.returncode==0 and dest.exists(): method='partial_clone_blob_none_checkout'
            else: err+=f" | clone rc={r.returncode} {r.stderr[-200:]}"
        except subprocess.TimeoutExpired:
            err+=' | clone_timeout_1800s'
    if method and dest.exists():
        sz=dbytes(dest)
        if sz>PER or total+sz>CAP:
            shutil.rmtree(dest,ignore_errors=True)
            p.update(status=f'deferred_oversize_{sz}_removed',actual_bytes=0,method=method)
        else:
            p.update(status='downloaded_quarantined',actual_bytes=sz,method=method); total+=sz
    else:
        shutil.rmtree(dest,ignore_errors=True)
        p.update(status='deferred_failed_partial_removed',actual_bytes=0,error=err[-400:])
    print(p['repo'],p['status'],p.get('actual_bytes'),flush=True); entries.append(p)
    json.dump(dict(wave=8,lane='C-solo-retry',entries=entries,batch_actual_bytes=total,
                   disk_free=shutil.disk_usage(ROOT).free,registry_written=False,executed=False),
              open(OUT,'w'),indent=1)
print('DONE',total,shutil.disk_usage(ROOT).free)
