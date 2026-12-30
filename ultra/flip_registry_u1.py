#!/usr/bin/env python3
"""Flip Pocket registry to invocable_now ONLY for Wave U1 PASS artifacts.
Updates every record whose normalized source matches a passed artifact.
Entrypoint points at the isolated venv + smoke; blocker records constraints."""
import json, re, sqlite3
from pathlib import Path
ROOT=Path.home()/"workspace/pocket-to-infinity"
def norm(src):
    s=(src or "").strip().lower(); s=re.sub(r"^https?://","",s)
    s=re.sub(r"\.git$","",s); s=re.sub(r"/tree/[0-9a-f]{7,}$","",s); s=re.sub(r"/$","",s)
    s=re.sub(r"^(pypi\.org/project/[^/]+)/.*$",r"\1",s)
    return re.sub(r"^(github\.com|pypi\.org/project)/","",s)
def main():
    results=json.loads((ROOT/"ultra/wave-u1-results.json").read_text())
    passed={r["artifact"]:r for r in results if r["status"]=="pass"}
    # polars PyPI record family shares the activated polars venv
    extra={}
    if "pola-rs/polars" in passed: extra["polars"]=passed["pola-rs/polars"]
    db=sqlite3.connect(ROOT/"index/catalog.sqlite",timeout=60)
    db.execute("BEGIN IMMEDIATE")
    flipped={}
    for idx,source,status in db.execute("select idx,source,invoke_status from invoke_registry").fetchall():
        key=norm(source); r=passed.get(key) or extra.get(key)
        if not r: continue
        entry=json.dumps([{"type":"python_venv","package":r["package"],"pinned":r.get("pinned"),
          "python":str(ROOT/"activated"/r["dir"]/"venv/bin/python"),
          "smoke":str(ROOT/"activated"/r["dir"]/"smoke.py"),
          "lockfile":str(ROOT/"activated"/r["dir"]/"requirements.lock.txt"),
          "wave":"ULTRA-U1","smoke_evidence":r.get("smoke_output","")[:300]}])
        db.execute("update invoke_registry set invoke_status='invocable_now',entrypoint=?,blocker=? where idx=?",
          (entry,"Activated Wave U1: isolated venv, wheel-only install, sandboxed offline synthetic smoke PASS. "
                 "No keys/live trading authorized by activation; use venv python in entrypoint.",idx))
        flipped.setdefault(key,[]).append(idx)
    db.commit()
    print(json.dumps({"artifacts_flipped":len(flipped),"records_flipped":sum(len(v) for v in flipped.values()),
                      "detail":{k:len(v) for k,v in sorted(flipped.items())}},indent=1))
    print("wave1 check",db.execute("select name,invoke_status from invoke_registry where idx in (7925,7908,7844,7917,7864)").fetchall())
    print("invocable_now total",db.execute("select count(*) from invoke_registry where invoke_status='invocable_now'").fetchone())
if __name__=="__main__": main()
