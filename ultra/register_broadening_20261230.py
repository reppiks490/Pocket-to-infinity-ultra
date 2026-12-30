#!/usr/bin/env python3
"""Register broadening slices: packages910 + data-ext540 + HF250 + MCP downloaded/corroborated>=3.
Single-writer, backup, dedupe name/url. Honest statuses; nothing executed."""
import json, sqlite3
from pathlib import Path
ROOT=Path.home()/"workspace/pocket-to-infinity"; DB=ROOT/"index/catalog.sqlite"
def load(p): return json.loads((ROOT/p).read_text())
mcp=[x for x in load("ultra/discovery-mcp-awesome-manifest.json") if x.get("downloaded_path") or len(str(x.get("source","")).split(";"))>=3]
batches=[("packages",load("ultra/discovery-packages-manifest.json"),"tool"),
 ("data-extensions",load("ultra/discovery-data-extensions-manifest.json"),"tool"),
 ("hf-pwc",load("ultra/discovery-hf-pwc-manifest.json"),None),
 ("mcp-awesome-corr3",mcp,"mcp")]
con=sqlite3.connect(DB,timeout=120); con.execute("PRAGMA busy_timeout=120000")
print("before",con.execute("select count(*),max(idx) from records").fetchone())
backup=ROOT/"ultra/catalog-pre-broadening-20261230-backup.sqlite"
if not backup.exists():
    b=sqlite3.connect(backup); con.backup(b); b.close(); print("backup",backup)
con.execute("BEGIN IMMEDIATE"); nxt=con.execute("select max(idx) from records").fetchone()[0]+1
added={}
try:
 for label,items,defkind in batches:
  n=dup=0
  for t in items:
    name=str(t["name"]); url=str(t.get("url") or "")
    if con.execute("select 1 from records where lower(name)=lower(?) or (lower(url)=lower(?) and url<>'')",(name,url)).fetchone():
        dup+=1; continue
    kind=defkind or (t.get("kind_suggested") if t.get("kind_suggested") in ("model","dataset","space","paper","paper_implementation") else "frontier")
    if kind in ("space","paper","paper_implementation"): kind="frontier"
    if kind=="dataset": kind="ecosystem"
    idx=nxt; nxt+=1
    dl=t.get("downloaded_path"); dl=None if dl in (None,"None","") else str(dl)
    if dl and not dl.startswith("/"): dl=str(ROOT/dl)
    blocker=str(t.get("blocker") or "catalog only; vet/activation per-item")
    if blocker=="None": blocker="quarantined download; activation vet pending" if dl else "catalog only; download+vet pending"
    desc=f"{label}: {t.get('description','')}"[:900]
    con.execute("INSERT INTO records VALUES (?,?,?,?,?,?,?,?,?,?,?)",
      (idx,kind,name,desc,str(t.get("category") or t.get("source") or t.get("ecosystem") or ""),"",blocker[:500],str(t.get("license") or "unknown"),url,"",f"discovery broadening 2026-12-30 {label}; {'downloaded quarantined' if dl else 'catalog only'}; not executed"))
    status="downloaded_quarantined_pending_vet_activation" if dl else "metadata_only_no_source_repo"
    try: byt=int(t.get("size_bytes") or 0)
    except: byt=0
    con.execute("INSERT INTO invoke_registry VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
      (idx,kind,name,"downloaded_quarantined" if dl else "metadata_only_catalog",dl or "",url,str(t.get("license") or "unknown"),byt,
       json.dumps([dict(type=label,source=t.get("source") or t.get("ecosystem"),popularity=str(t.get("popularity"))[:200])]),
       status,blocker[:600],json.dumps(dict(source=label))))
    n+=1
  added[label]=(n,dup); print(label,n,"dup",dup)
 con.commit()
except Exception:
 con.rollback(); raise
print("after",con.execute("select count(*),max(idx) from records").fetchone())
print("invocable",con.execute("select count(*) from invoke_registry where invoke_status like 'invocable_now%' or invoke_status='public_api_no_key'").fetchone()[0]+1000)
con.close()
