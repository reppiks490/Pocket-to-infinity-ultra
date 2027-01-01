#!/usr/bin/env python3
"""Register Composio new toolkits (blocked, key) + new-horizons wave3 downloaded.
Single-writer BEGIN IMMEDIATE, backup first, dedupe. Nothing executed."""
import json, sqlite3
from pathlib import Path
ROOT=Path.home()/"workspace/pocket-to-infinity"; DB=ROOT/"index/catalog.sqlite"
con=sqlite3.connect(DB,timeout=120); con.execute("PRAGMA busy_timeout=120000")
before=con.execute("select count(*),max(idx) from records").fetchone(); print("before",before)
backup=ROOT/"ultra/catalog-pre-discovery-20261230-backup.sqlite"
if not backup.exists():
    b=sqlite3.connect(backup); con.backup(b); b.close(); print("backup",backup)
comp=json.loads((ROOT/"ultra/composio-toolkits-manifest.json").read_text())
wave=json.loads((ROOT/"ultra/new-horizons-wave3-manifest.json").read_text())
con.execute("BEGIN IMMEDIATE")
nxt=con.execute("select max(idx) from records").fetchone()[0]+1
added={"composio":0,"wave3":0,"skipped_dup":0}
try:
    for t in comp:
        if t["already_in_pocket"]: continue
        name=f"composio:{t['slug']}"
        if con.execute("select 1 from records where lower(name)=lower(?)",(name,)).fetchone():
            added["skipped_dup"]+=1; continue
        idx=nxt; nxt+=1
        auth=",".join(t.get("auth_types") or [t.get("auth_type","")])
        desc=f"Composio toolkit: {t['description']} | auth: {auth}"+(" | Instant (Composio balance)" if t.get("instant") else "")+(" | Composio-managed auth" if t.get("is_composio_managed") else "")
        con.execute("INSERT INTO records VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (idx,"tool",name,desc,t.get("category",""),"","COMPOSIO_API_KEY + provider auth/consent per toolkit; catalog only, not connected","Composio platform terms",t["source_url"],"","composio catalog 2026-12-30; blocked on COMPOSIO_API_KEY"))
        con.execute("INSERT INTO invoke_registry VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (idx,"tool",name,"metadata_only_catalog","",t["source_url"],"Composio platform terms",0,
             json.dumps([dict(type="composio_toolkit",slug=t["slug"],auth_types=t.get("auth_types"),instant=bool(t.get("instant")))]),
             "invocable_after_connect",
             "requires COMPOSIO_API_KEY (verified keyless API 401) + provider auth/consent for this toolkit"+("; Instant: Composio account+balance instead of provider key" if t.get("instant") else ""),
             json.dumps(dict(source="composio.dev/toolkits public catalog",in_llms_full=bool(t.get("in_llms_full_public_nonduplicate"))))))
        added["composio"]+=1
    for r in wave["top50"]:
        if not r.get("downloaded_path"): continue
        repo=r["name"]; url=r["repo_url"]
        if con.execute("select 1 from records where lower(url)=lower(?) or lower(name)=lower(?)",(url,repo)).fetchone():
            added["skipped_dup"]+=1; continue
        idx=nxt; nxt+=1
        desc=f"new-horizons-wave3 score {r['score']}: {r.get('why','')} | stars {r.get('stars')}"
        if r.get("study_only"): desc+=" | STUDY-ONLY copyleft — do not embed without license review"
        path=str(ROOT/r["downloaded_path"])
        con.execute("INSERT INTO records VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (idx,"frontier",repo,desc,r.get("category",""),"","quarantined; vet activation per-item after review; no execution"+("; STUDY-ONLY" if r.get("study_only") else ""),r.get("license",""),url,r.get("head",""),"new-horizons quarantined wave3; shallow clone downloaded; not executed/installed"))
        con.execute("INSERT INTO invoke_registry VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (idx,"frontier",repo,"downloaded_shallow_clone",path,url+".git",r.get("license",""),r.get("size_bytes") or 0,
             json.dumps([dict(type="repository",head=r.get("head"))]),
             "downloaded_quarantined_pending_vet_activation",
             "vet-scan recorded; activation/execution per-item after review"+("; STUDY-ONLY copyleft" if r.get("study_only") else ""),
             json.dumps(dict(vet=r.get("vet"),license_files=r.get("license_files")))))
        added["wave3"]+=1
    con.commit()
except Exception:
    con.rollback(); raise
after=con.execute("select count(*),max(idx) from records").fetchone()
inv=con.execute("select count(*) from invoke_registry where invoke_status like 'invocable_now%' or invoke_status='public_api_no_key'").fetchone()[0]
print("added",added,"after",after,"invocable_registry_rows",inv,"+1000 bound =",inv+1000)
con.close()
