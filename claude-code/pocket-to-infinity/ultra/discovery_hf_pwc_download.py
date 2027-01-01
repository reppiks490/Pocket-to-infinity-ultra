#!/usr/bin/env python3
"""Phase 2: curate manifest + download small code-only quarantined batch. Nothing executed."""
import json, os, re, shutil, subprocess, time, urllib.request
from collections import Counter

ROOT="/home/hatch/workspace/pocket-to-infinity"; ULTRA=f"{ROOT}/ultra"; QUAR=f"{ROOT}/references/downloads"
UA={"User-Agent":"pocket-to-infinity-discovery/1.0"}
data=json.load(open(f"{ULTRA}/tmp/discovery-hf-pwc-scout.json"))
new=data["new"]
for c in new:
    if c["kind_suggested"]=="paper_implementation" and not (c["popularity"].get("upvotes") or c["popularity"].get("githubStars")):
        c["_score"]-=45  # arXiv-only, unvalidated popularity
new.sort(key=lambda c:-c["_score"])

def slug(s): return re.sub(r"[^A-Za-z0-9._-]+","-",s).strip("-")[:90]
def get_json(url):
    req=urllib.request.Request(url,headers=UA)
    with urllib.request.urlopen(req,timeout=60) as r: return json.load(r)

# ---- curate manifest ----
BAD_MODEL=re.compile(r"(gguf|abliterat|uncensored|heretic)",re.I)
caps={"model":70,"dataset":50,"space":60,"paper_implementation":50,"paper":20}
catcap={"model":10,"dataset":9,"space":25,"paper_implementation":50,"paper":20}
manifest=[]; kind_n=Counter(); cat_n=Counter(); author_n=Counter()
for c in new:
    k=c["kind_suggested"]
    if kind_n[k]>=caps[k]: continue
    if k=="model" and (BAD_MODEL.search(c["name"]) or c.get("_library")=="gguf"): continue
    if cat_n[(k,c["category"])]>=catcap[k]: continue
    author=c["name"].split("/")[0].lower() if "/" in c["name"] else ""
    if author and author_n[(k,author)]>=4: continue
    manifest.append(c); kind_n[k]+=1; cat_n[(k,c["category"])]+=1
    if author: author_n[(k,author)]+=1
print("manifest curated",len(manifest),dict(kind_n))

# ---- tree inspection for HF candidates (top slice per kind) ----
WEIGHT_EXT=(".safetensors",".bin",".pt",".pth",".onnx",".gguf",".ckpt",".h5",".msgpack",".parquet",".arrow",".zip",".tar",".gz",".mp4",".wav",".flac",".jpg",".png")
def tree_files(c, max_pages=6):
    plural={"model":"models","dataset":"datasets","space":"spaces"}[c["kind_suggested"]]
    url=f"https://huggingface.co/api/{plural}/{c['name']}/tree/main?recursive=true"
    files=[]
    for _ in range(max_pages):
        req=urllib.request.Request(url,headers=UA)
        with urllib.request.urlopen(req,timeout=60) as r:
            files+=json.load(r); link=r.headers.get("Link") or ""
        m=re.search(r'<([^>]+)>;\s*rel="next"',link)
        if not m: break
        url=m.group(1)
    return files

def tree_info(c):
    try:
        files=tree_files(c)
    except Exception as e:
        c["_tree_err"]=str(e); return
    c["_files"]=files
    code=weights=total=0; nfiles=0; big_nonlfs=0
    for f in files:
        if f.get("type")!="file": continue
        nfiles+=1; size=f.get("size") or 0; total+=size
        is_lfs=bool(f.get("lfs"))
        if is_lfs or f["path"].lower().endswith(WEIGHT_EXT):
            weights+=size
            if not is_lfs: big_nonlfs+=size
        else:
            code+=size
    c["_tree"]={"files":nfiles,"total_bytes":total,"code_bytes_est":code,"weights_data_bytes":weights,"big_nonlfs_bytes":big_nonlfs}

inspect_n={"model":45,"dataset":30,"space":40}
seen=Counter()
for c in manifest:
    k=c["kind_suggested"]
    if k in inspect_n and seen[k]<inspect_n[k]:
        tree_info(c); seen[k]+=1; time.sleep(0.15)
        t=c.get("_tree") or {}
        print("tree",k,c["name"][:60],"codeMB",round((t.get("code_bytes_est") or 0)/1e6,2),"weightsGB",round((t.get("weights_data_bytes") or 0)/1e9,2),c.get("_tree_err",""))

# ---- select downloads ----
MAX_CODE=40_000_000; MAX_TOTAL_DL=1_200_000_000
targets={"space":16,"model":16,"dataset":10,"paper_implementation":12}
selected=[]; sel_n=Counter(); sel_cat=Counter(); sel_author=Counter()
# spaces/models/datasets: require tree, code<=40MB, big non-LFS <=40MB (clone would pull it)
for c in manifest:
    k=c["kind_suggested"]
    if k not in targets or k=="paper_implementation": continue
    if sel_n[k]>=targets[k]: continue
    t=c.get("_tree")
    if not t: continue
    if t["code_bytes_est"]>MAX_CODE or t["big_nonlfs_bytes"]>MAX_CODE: 
        c["blocker"]=f"code/non-LFS payload {round((t['code_bytes_est']+t['big_nonlfs_bytes'])/1e6,1)}MB exceeds 40MB code-only cap; not downloaded"
        continue
    if k=="space" and c.get("_sdk")=="static" and sel_n[k]>=8: continue  # prefer runnable apps
    catkey=(k,c["category"])
    if k=="model" and sel_cat[catkey]>=3: continue
    author=c["name"].split("/")[0].lower()
    if sel_author[(k,author)]>=2: continue
    selected.append(c); sel_n[k]+=1; sel_cat[catkey]+=1; sel_author[(k,author)]+=1
# papers: github size/license via API for top 30
paper_cands=[c for c in manifest if c["kind_suggested"]=="paper_implementation" and c.get("_github")][:30]
for c in paper_cands:
    if sel_n["paper_implementation"]>=targets["paper_implementation"]: break
    m=re.search(r"github\.com/([^/]+/[^/#?]+)",c["_github"])
    if not m: continue
    repo=m.group(1).removesuffix(".git")
    try:
        info=get_json(f"https://api.github.com/repos/{repo}")
    except Exception as e:
        c["blocker"]=f"github api check failed: {e}"; continue
    c["_gh_size_kb"]=info.get("size"); c["_gh_stars"]=info.get("stargazers_count")
    lic=(info.get("license") or {}).get("spdx_id")
    if lic and lic!="NOASSERTION": c["license"]=lic
    if info.get("archived"): c["blocker"]="repo archived; skipped download"; continue
    if (info.get("size") or 0)>120_000:  # >120MB repo
        c["blocker"]=f"github repo {round(info['size']/1000)}MB exceeds 120MB cap; clone manually: git clone --depth 1 {c['_github']}"
        continue
    selected.append(c); sel_n["paper_implementation"]+=1
    time.sleep(0.2)
print("selected",len(selected),dict(sel_n))
for c in selected: print(" SEL",c["kind_suggested"],c["name"][:70],c["category"])

# ---- download (shallow, LFS skipped, nothing executed) ----
os.makedirs(QUAR,exist_ok=True)
env=dict(os.environ, GIT_LFS_SKIP_SMUDGE="1", GIT_TERMINAL_PROMPT="0")
total_dl=0; downloaded=[]
def dir_size(p):
    s=0
    for dp,_,fs in os.walk(p):
        for f in fs:
            try: s+=os.path.getsize(os.path.join(dp,f))
            except OSError: pass
    return s

for c in selected:
    k=c["kind_suggested"]
    if k=="paper_implementation":
        repo=re.search(r"github\.com/([^/]+/[^/#?]+)",c["_github"]).group(1).removesuffix(".git")
        dest_name="paper-"+slug(repo); clone_url=f"https://github.com/{repo}.git"
    else:
        dest_name=f"hf-{k}-"+slug(c["name"]); clone_url=c["url"]+".git" if False else c["url"]
        # HF git endpoints: models https://huggingface.co/<id>, datasets .../datasets/<id>, spaces .../spaces/<id>
    dest=os.path.join(QUAR,dest_name)
    rel=f"references/downloads/{dest_name}"
    if os.path.exists(dest):
        c["downloaded_path"]=rel; c["size_bytes"]=dir_size(dest)
        c["blocker"]="already present in quarantine (not re-downloaded)"
        downloaded.append(c); print("exists",dest_name,c["size_bytes"]); continue
    if total_dl>MAX_TOTAL_DL:
        c["blocker"]="batch byte cap reached; not downloaded"; continue
    if k=="paper_implementation":
        print("clone",clone_url,"->",dest_name,flush=True)
        try:
            r=subprocess.run(["git","clone","--depth","1","--quiet",clone_url,dest],
                             env=env,timeout=240,capture_output=True,text=True)
        except subprocess.TimeoutExpired:
            shutil.rmtree(dest,ignore_errors=True); c["blocker"]="git clone timed out (240s); removed partial"; continue
        if r.returncode!=0:
            shutil.rmtree(dest,ignore_errors=True)
            c["blocker"]=f"git clone failed rc={r.returncode}: {(r.stderr or '')[:200]}"; print(" FAIL",c["blocker"]); continue
        if dir_size(dest)>150_000_000:
            shutil.rmtree(dest,ignore_errors=True); c["blocker"]="clone exceeded 150MB post-check; removed"; continue
    else:
        # HF: file-by-file code/config only (allowlist ext, <=3MB/file, <=40MB total, no LFS/weights/data)
        print("hf-code",c["name"],"->",dest_name,flush=True)
        CODE_EXT=(".py",".md",".json",".yaml",".yml",".toml",".txt",".cfg",".ini",".sh",".js",".ts",".tsx",".jsx",".html",".css",".jinja",".jinja2",".template",".xml",".csv",".gitattributes",".gitignore",".dockerfile")
        os.makedirs(dest,exist_ok=True); got=0; nfiles=0; skipped=0
        try:
            files=c.get("_files") or tree_files(c)
            for f in files:
                if f.get("type")!="file" or f.get("lfs"): skipped+=1; continue
                path=f["path"]; size=f.get("size") or 0
                base=os.path.basename(path).lower()
                if not (path.lower().endswith(CODE_EXT) or base in ("license","dockerfile","makefile","requirements","notice") or "." not in base):
                    skipped+=1; continue
                if size>3_000_000 or got+size>40_000_000 or nfiles>=600:
                    skipped+=1; continue
                if ".." in path.split("/"): continue
                import urllib.parse as _up
                raw=f"{c['url']}/resolve/main/"+_up.quote(path)
                req=urllib.request.Request(raw,headers=UA)
                with urllib.request.urlopen(req,timeout=60) as resp:
                    blob=resp.read(3_000_001)
                if len(blob)>3_000_000: skipped+=1; continue
                outp=os.path.join(dest,path); os.makedirs(os.path.dirname(outp),exist_ok=True)
                with open(outp,"wb") as fh: fh.write(blob)
                got+=len(blob); nfiles+=1
        except Exception as e:
            shutil.rmtree(dest,ignore_errors=True); c["blocker"]=f"hf code download failed: {e}"; print(" FAIL",c["blocker"]); continue
        if nfiles==0:
            shutil.rmtree(dest,ignore_errors=True); c["blocker"]="no code/config files found in repo tree; nothing downloaded"; continue
        c["_code_files"]=nfiles; c["_skipped_files"]=skipped
        with open(os.path.join(dest,"POCKET-QUARANTINE-NOTE.txt"),"w") as fh:
            fh.write(f"Source: {c['url']}\nCode/config only ({nfiles} files, {got} bytes). Weights/data/LFS NOT downloaded.\nNothing executed. Vet before activation.\n")
    sz=dir_size(dest); c["downloaded_path"]=rel; c["size_bytes"]=sz; total_dl+=sz; downloaded.append(c)
    # blocker field carries weights note for HF kinds
    t=c.get("_tree") or {}
    if k in ("model","dataset"):
        w=t.get("weights_data_bytes") or 0
        cmd=(f"huggingface-cli download {c['name']}" if k=="model" else f"huggingface-cli download --repo-type dataset {c['name']}")
        c["blocker"]=(f"code/config only quarantined (LFS skipped); weights/data NOT downloaded: "
                      f"{round(w/1e9,3)}GB — fetch later with: {cmd}"
                      + ("  [>500MB: exceeds batch weight cap]" if w>500_000_000 else ""))
    elif k=="space":
        w=t.get("weights_data_bytes") or 0
        c["blocker"]=f"space code only quarantined, not executed; LFS assets skipped ({round(w/1e6,1)}MB); run only after vet/activation"
    else:
        c["blocker"]=f"paper implementation quarantined, not executed; arXiv:{c.get('_arxiv')}"
    print(" ok",dest_name,round(sz/1e6,2),"MB")

# blockers for non-downloaded manifest entries
for c in manifest:
    if c.get("downloaded_path"): continue
    if c.get("blocker"): continue
    t=c.get("_tree") or {}
    if c["kind_suggested"] in ("model","dataset") and t:
        w=t.get("weights_data_bytes") or 0
        cmd=(f"huggingface-cli download {c['name']}" if c["kind_suggested"]=="model"
             else f"huggingface-cli download --repo-type dataset {c['name']}")
        c["blocker"]=f"not in download batch; weights/data {round(w/1e9,3)}GB via: {cmd}"
    elif c["kind_suggested"]=="paper":
        c["blocker"]="no linked code repo; paper only"
    else:
        c["blocker"]="not in download batch (rank/cap); scouted only"

# ---- write manifest (exact requested fields) ----
out=[]
for c in manifest:
    out.append({f:c.get(f) for f in
                ["name","url","kind_suggested","category","description","popularity","license",
                 "downloaded_path","size_bytes","blocker"]})
with open(f"{ULTRA}/discovery-hf-pwc-manifest.json","w") as f:
    json.dump(out,f,indent=1)
stats={"scouted_raw":data["scouted_raw"],"unique":data["unique"],"dup_registry":data["dup"],
       "new":len(new),"manifest":len(out),"downloaded":len([c for c in manifest if c.get('downloaded_path')]),
       "downloaded_bytes":sum(c.get("size_bytes") or 0 for c in manifest),
       "by_kind_manifest":dict(Counter(c['kind_suggested'] for c in manifest)),
       "by_kind_downloaded":dict(Counter(c['kind_suggested'] for c in manifest if c.get('downloaded_path'))),
       "source_counts":data["source_counts"]}
with open(f"{ULTRA}/tmp/discovery-hf-pwc-stats.json","w") as f: json.dump(stats,f,indent=1)
print(json.dumps(stats,indent=1))
