import json,re,sqlite3
from pathlib import Path
ROOT=Path.home()/"workspace/pocket-to-infinity"
def norm(src):
    s=(src or "").strip().lower(); s=re.sub(r"^https?://","",s); s=re.sub(r"\.git$","",s)
    s=re.sub(r"/tree/[0-9a-f]{7,}$","",s); s=re.sub(r"/$","",s)
    return re.sub(r"^(github\.com|pypi\.org/project)/","",s)
results=[]
for lane in "ABCD":
    results+=json.loads((ROOT/f"ultra/wave-u5-lane{lane}.json").read_text())
passed={r["artifact"].lower():r for r in results if r["status"]=="pass"}
failed={r["artifact"].lower():r for r in results if r["status"]!="pass"}
print("pass",len(passed),"non-pass",len(failed),sorted(failed))
db=sqlite3.connect(ROOT/"index/catalog.sqlite",timeout=60)
db.execute("PRAGMA busy_timeout=60000")
bak=ROOT/"ultra/catalog-pre-u5-flip-backup.sqlite"
if not bak.exists():
    b=sqlite3.connect(bak); db.backup(b); b.close(); print("backup",bak)
db.execute("BEGIN IMMEDIATE")
# re-check counts inside transaction (parallel Infisical lane may register)
before=db.execute("select count(*) from invoke_registry").fetchone()[0]
before_inv=db.execute("select invoke_status,count(*) from invoke_registry where invoke_status like 'invocable%' or invoke_status='public_api_no_key' group by 1").fetchall()
print("in-txn registry rows",before,"invocable components",before_inv)
flipped={}; protected={}
for idx,source,status in db.execute("select idx,source,invoke_status from invoke_registry").fetchall():
    key=norm(source); r=passed.get(key)
    if not r: continue
    if status!="downloaded_quarantined_pending_vet_activation":
        protected.setdefault(key,[]).append((idx,status)); continue
    entry=json.dumps([{"type":"python_venv","package":r.get("package") or r["dir"],"pinned":r.get("pinned"),
      "python":str(ROOT/"activated"/r["dir"]/"venv/bin/python"),
      "smoke":str(ROOT/"activated"/r["dir"]/"smoke.py"),
      "lockfile":str(ROOT/"activated"/r["dir"]/"requirements.lock.txt"),
      "wave":"ULTRA-U5","smoke_evidence":(r.get("smoke_output") or "")[:300]}])
    qual=(" Qualification: "+r["qualification"]) if r.get("qualification") else ""
    db.execute("update invoke_registry set invoke_status='invocable_now',entrypoint=?,blocker=? where idx=?",
      (entry,"Activated Wave U5 (Da explicit authorization 2026-12-30 15:16 CT): isolated venv, "
             "wheel-only/digest-verified prebuilt/npm-integrity install, sandboxed offline synthetic smoke PASS. "
             "No keys/live trading authorized by activation; use venv python in entrypoint."+qual,idx))
    flipped.setdefault(key,[]).append(idx)
after=db.execute("select count(*) from invoke_registry").fetchone()[0]
assert after==before, (before,after)
db.commit()
print(json.dumps({"artifacts_flipped":len(flipped),"records_flipped":sum(len(v) for v in flipped.values()),
 "detail":{k:v for k,v in sorted(flipped.items())},
 "protected_not_overwritten":{k:len(v) for k,v in sorted(protected.items())},
 "protected_total":sum(len(v) for v in protected.values()),
 "registry_rows_before_after":[before,after]},indent=1))
print("invocable counts",db.execute("select invoke_status,count(*) from invoke_registry where invoke_status like 'invocable%' or invoke_status='public_api_no_key' group by 1").fetchall())
print("registry total",db.execute("select count(*) from invoke_registry").fetchone()[0])
