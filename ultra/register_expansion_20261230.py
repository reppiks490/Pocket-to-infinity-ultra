#!/usr/bin/env python3
"""Register frontier wave4 (25) + new-horizons wave2 (18) quarantined.
Single-writer; BEGIN IMMEDIATE; backup first; dedupe by url/name.
Metadata only — nothing from downloaded repos is executed."""
import json, os, sqlite3, sys
from pathlib import Path
ROOT = Path.home() / "workspace/pocket-to-infinity"
DB = ROOT / "index/catalog.sqlite"
BATCHES = [
    ("frontier-wave4", ROOT/"ultra/phase3-frontier-wave4-manifest.json",
     "frontier_phase3_wave4_quarantined",
     "frontier quarantined wave4; shallow clone downloaded; not executed/installed"),
    ("new-horizons-wave2", ROOT/"ultra/new-horizons-wave2-manifest.json",
     "new_horizons_wave2_quarantined",
     "new-horizons quarantined wave2; shallow clone downloaded; not executed/installed"),
]
def dir_bytes(p):
    total=0
    for dp,dn,fn in os.walk(p):
        for f in fn:
            try: total+=os.lstat(os.path.join(dp,f)).st_size
            except OSError: pass
    return total
con=sqlite3.connect(DB, timeout=60); con.execute("PRAGMA busy_timeout=60000")
before=con.execute("select count(*),max(idx) from records").fetchone()
print("before",before)
backup=ROOT/"ultra/catalog-pre-expansion-20261230-backup.sqlite"
if not backup.exists():
    b=sqlite3.connect(backup); con.backup(b); b.close(); print("backup",backup)
con.execute("BEGIN IMMEDIATE")
cur_max=con.execute("select max(idx) from records").fetchone()[0]
nxt=cur_max+1; summary={}
try:
    for wave,mf,cls,status in BATCHES:
        data=json.loads(mf.read_text()); reg=[]
        for rec in data["results"]:
            repo=rec.get("full_repo") or rec["repo"]; url=rec["url"]
            dup=con.execute("select idx from records where lower(url)=lower(?) or lower(name)=lower(?)",(url,repo)).fetchone()
            if dup:
                reg.append({"repo":repo,"idx":dup[0],"already":True}); print("already",repo,dup[0]); continue
            idx=nxt; nxt+=1
            why=rec.get("why") or f"new-horizons rank {rec.get('rank')} score {rec.get('score')}"
            desc=f"{wave}: {why}"
            if rec.get("study_only"): desc+=f" | STUDY-ONLY ({rec.get('study_only_reason')}) — do not embed without license review"
            if repo=="daytonaio/daytona": desc+=" | NOTE: gutted repo, core moved private June 2026, unmaintained stub"
            con.execute("INSERT INTO records VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (idx,"frontier",repo,desc,rec.get("category",""),"",
                 "quarantined; vet activation per-item after review; no execution"
                 +(f"; STUDY-ONLY {rec.get('study_only_reason')}" if rec.get("study_only") else ""),
                 rec["license"],url,rec["head"],status))
            vet=rec["vet"]; byt=rec.get("bytes") or dir_bytes(rec["path"])
            vet_flags=json.dumps(dict(files_scanned=vet.get("files_scanned"),flags=vet.get("flags"),
                install_hooks=vet.get("install_hooks"),manifest_sha256=rec.get("manifest_sha256"),
                file_count=rec.get("file_count")))
            con.execute("INSERT INTO invoke_registry VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                (idx,"frontier",repo,"downloaded_shallow_clone",rec["path"],url+".git",
                 rec["license"],byt,json.dumps([dict(type="repository",head=rec["head"])]),
                 "downloaded_quarantined_pending_vet_activation",
                 "vet-scan recorded; activation/execution per-item after review + deps/credentials as applicable"
                 +(f"; STUDY-ONLY {rec.get('study_only_reason')}" if rec.get("study_only") else ""),vet_flags))
            con.execute("INSERT INTO ref_install VALUES (?,?,?,?,?)",
                (idx,cls,"downloaded_quarantined",json.dumps(vet.get("flags")),rec.get("manifest_sha256")))
            reg.append({"repo":repo,"idx":idx}); print("registered",repo,idx)
        data["registered"]=reg; mf.write_text(json.dumps(data,indent=1))
        summary[wave]=reg
    con.commit()
except Exception:
    con.rollback(); raise
after=con.execute("select count(*),max(idx) from records").fetchone()
inv=con.execute("select count(*) from invoke_registry where invoke_status like 'invocable%'").fetchone()[0]
print("after",after,"invocable_registry_rows",inv)
con.close()
print(json.dumps(summary))
