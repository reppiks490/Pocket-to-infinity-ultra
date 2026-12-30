import json,re,sqlite3
from pathlib import Path
ROOT=Path.home()/"workspace/pocket-to-infinity"
def norm(src):
    s=(src or "").strip().lower(); s=re.sub(r"^https?://","",s); s=re.sub(r"\.git$","",s)
    s=re.sub(r"/tree/[0-9a-f]{7,}$","",s); s=re.sub(r"/$","",s)
    return re.sub(r"^(github\.com|pypi\.org/project)/","",s)
results=[]
for lane in "ABCD":
    results+=json.loads((ROOT/f"ultra/wave-u3-lane{lane}.json").read_text())
passed={r["artifact"].lower():r for r in results if r["status"]=="pass"}
failed={r["artifact"].lower():r for r in results if r["status"]!="pass"}
print("pass",len(passed),"fail",len(failed),sorted(failed))
db=sqlite3.connect(ROOT/"index/catalog.sqlite",timeout=60); db.execute("BEGIN IMMEDIATE")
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
      "wave":"ULTRA-U3","smoke_evidence":(r.get("smoke_output") or "")[:300]}])
    qual=(" Qualification: "+r["qualification"]) if r.get("qualification") else ""
    db.execute("update invoke_registry set invoke_status='invocable_now',entrypoint=?,blocker=? where idx=?",
      (entry,"Activated Wave U3: isolated venv, wheel-only install, sandboxed offline synthetic smoke PASS. "
             "No keys/live trading authorized by activation; use venv python in entrypoint."+qual,idx))
    flipped.setdefault(key,[]).append(idx)
blockers={
 "treeverse/dvc":"Wave U3 FAIL: wheel-only install impossible — dvc dep hydra-core requires antlr4-python3-runtime (==4.9.*/==4.8) which publishes no wheel. Not installed (no sdist workaround).",
 "assafelovic/gpt-researcher":"Wave U3 FAIL: wheel-only install impossible — gpt-researcher requires docopt>=0.6.2 which publishes no wheel. Not installed (no sdist workaround).",
 "microsoft/pyrit":"Wave U3 FAIL: wheel-only install impossible — pyrit requires ecoji>=0.1.1 which publishes no wheel. Not installed (no sdist workaround).",
}
for idx,source,status in db.execute("select idx,source,invoke_status from invoke_registry").fetchall():
    b=blockers.get(norm(source))
    if b and status=="downloaded_quarantined_pending_vet_activation":
        db.execute("update invoke_registry set blocker=? where idx=?",(b,idx))
db.commit()
print(json.dumps({"artifacts_flipped":len(flipped),"records_flipped":sum(len(v) for v in flipped.values()),
 "detail":{k:len(v) for k,v in sorted(flipped.items())},
 "protected_not_overwritten":{k:len(v) for k,v in sorted(protected.items())},
 "protected_total":sum(len(v) for v in protected.values())},indent=1))
print("invocable counts",db.execute("select invoke_status,count(*) from invoke_registry where invoke_status like 'invocable%' or invoke_status='public_api_no_key' group by 1").fetchall())
