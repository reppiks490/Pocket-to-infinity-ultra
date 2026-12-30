import json,re,sqlite3
from pathlib import Path
ROOT=Path.home()/"workspace/pocket-to-infinity"
def norm(src):
    s=(src or "").strip().lower(); s=re.sub(r"^https?://","",s); s=re.sub(r"\.git$","",s)
    s=re.sub(r"/tree/[0-9a-f]{7,}$","",s); s=re.sub(r"/$","",s)
    return re.sub(r"^(github\.com|pypi\.org/project)/","",s)
results=[]
for lane in "ABC":
    results+=json.loads((ROOT/f"ultra/wave-u2-lane{lane}.json").read_text())
passed={r["artifact"].lower():r for r in results if r["status"]=="pass"}
notes={
 "mem0ai/mem0":" Qualification: PASS is import+MemoryConfig only; Memory() construction unproven offline (needs LLM/embedder keys).",
 "nixtla/neuralforecast":" CPU-only torch==2.9.1+cpu.",
 "virattt/ai-hedge-fund":" Local-tree install aihf 2.7.2 (PyPI ai-hedge-fund is a different package, not used).",
 "tauricresearch/tradingagents":" TypeScript app built in activated/tradingagents/app (npm ci --ignore-scripts + tsc); smoke wraps node cli --help.",
}
db=sqlite3.connect(ROOT/"index/catalog.sqlite",timeout=60); db.execute("BEGIN IMMEDIATE")
flipped={}
for idx,source,status in db.execute("select idx,source,invoke_status from invoke_registry").fetchall():
    key=norm(source); r=passed.get(key)
    if not r: continue
    entry=json.dumps([{"type":"python_venv","package":r.get("package") or r["dir"],"pinned":r.get("pinned"),
      "python":str(ROOT/"activated"/r["dir"]/"venv/bin/python"),
      "smoke":str(ROOT/"activated"/r["dir"]/"smoke.py"),
      "lockfile":str(ROOT/"activated"/r["dir"]/"requirements.lock.txt"),
      "wave":"ULTRA-U2","smoke_evidence":(r.get("smoke_output") or "")[:300]}])
    db.execute("update invoke_registry set invoke_status='invocable_now',entrypoint=?,blocker=? where idx=?",
      (entry,"Activated Wave U2: isolated venv, wheel-only install (local-tree/TS exceptions noted), sandboxed offline synthetic smoke PASS. "
             "No keys/live trading authorized by activation; use venv python in entrypoint."+notes.get(key,""),idx))
    flipped.setdefault(key,[]).append(idx)
# blockers for non-pass batch items, exact
blockers={
 "microsoft/rd-agent":"Wave U2 FAIL: wheel-only install impossible — rdagent depends on pandarallel which publishes no wheel. Not installed (no sdist workaround).",
 "google-research/timesfm":"Wave U2 STOPPED owner decision: TimesFM 3.0 pretrained weights under timesfm-non-commercial-license-v1.0 (non-commercial/non-production); weights not downloaded. Code Apache-2.0, weights <=2.5 Apache-2.0.",
 "barter-rs/barter-rs":"Wave U2 study-only: Rust crates published on crates.io (barter etc.), no published binary; no forced source build per protocol.",
}
for idx,source in db.execute("select idx,source from invoke_registry").fetchall():
    b=blockers.get(norm(source))
    if b: db.execute("update invoke_registry set blocker=? where idx=?",(b,idx))
db.commit()
print(json.dumps({"artifacts_flipped":len(flipped),"records_flipped":sum(len(v) for v in flipped.values()),
 "detail":{k:len(v) for k,v in sorted(flipped.items())}},indent=1))
print("status counts",db.execute("select invoke_status,count(*) from invoke_registry where invoke_status like 'invocable%' group by 1").fetchall())
