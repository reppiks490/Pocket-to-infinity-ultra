#!/usr/bin/env python3
"""ULTRA Phase 1 ranker. Static registry data only; executes no downloaded code."""
import json, re, sqlite3, collections, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from curated_phase1 import CUR, KW
ROOT = Path.home()/"workspace/pocket-to-infinity"
DB = ROOT/"index/catalog.sqlite"
OUT = ROOT/"ultra/phase1-activation-queue.jsonl"
WAVE1 = {"github.com/polakowo/vectorbt","github.com/nautechsystems/nautilus_trader",
         "github.com/ccxt/ccxt","github.com/openbq-org/openbb","github.com/dgunning/edgartools"}
def norm(src):
    s=(src or "").strip().lower()
    s=re.sub(r"^https?://","",s); s=re.sub(r"\.git$","",s)
    s=re.sub(r"/tree/[0-9a-f]{7,}$","",s); s=re.sub(r"/$","",s)
    s=re.sub(r"^(pypi\.org/project/[^/]+)/.*$",r"\1",s)
    return s
def main():
    db=sqlite3.connect(f"file:{DB}?mode=ro",uri=True); db.row_factory=sqlite3.Row
    rows=db.execute("""SELECT i.*, r.description AS rdesc FROM invoke_registry i
      LEFT JOIN records r ON r.idx=i.idx
      WHERE i.invoke_status IN ('downloaded_quarantined_pending_vet_activation','partial_weights_excluded')""").fetchall()
    groups=collections.defaultdict(list)
    for r in rows: groups[norm(r["source"])].append(r)
    out=[]
    for slug,rs in groups.items():
        names=sorted({r["name"] for r in rs}); kinds=sorted({r["kind"] for r in rs})
        desc=max((r["rdesc"] or "" for r in rs),key=len)
        lic=next((r["license"] for r in rs if r["license"] and r["license"]!="present_unclassified"),None) \
            or next((r["license"] for r in rs if r["license"]),None)
        nbytes=max(r["bytes"] or 0 for r in rs)
        vet=[json.loads(r["vet_flags"]) for r in rs if r["vet_flags"]]
        flags={}
        for v in vet:
            for k,val in (v.get("flags") or {}).items(): flags[k]=max(flags.get(k,0),val)
        hooks=sorted({h for v in vet for h in (v.get("install_hooks") or [])})
        entry=sorted({e.get("type") for r in rs for e in json.loads(r["entrypoint"] or "[]") if isinstance(e,dict)})
        partial=any(r["invoke_status"]=="partial_weights_excluded" for r in rs)
        key=re.sub(r"^(github\.com|pypi\.org/project)/","",slug)
        cur=CUR.get(key); reasons=[]
        if cur:
            cat,benefit,route,pip,why=cur; reasons.append(why)
        else:
            text=(slug+" "+" ".join(names)+" "+desc).lower(); benefit=30; cat="general"; route="inspect"; pip=None
            for pat,pts,c,why in KW:
                if re.search(pat,text):
                    if benefit==30: cat=c
                    benefit+=pts; reasons.append(why+f" +{pts}")
            benefit=min(benefit,82)
            if "python_package" in entry: route="pip?"
            elif "skills" in entry: route="skills-text"
        if partial:
            benefit=min(benefit,45); route="weights-blocked"
            reasons.append("weights excluded at download; needs weight download + runtime decision")
        ease={"pip":90,"pip?":55,"data-only":85,"skills-text":45,"repo-code":40,"js":45,"js-python":50,
              "binary":55,"java":35,"dotnet-service":25,"service":30,"inspect":35,"weights-blocked":10,"blocked":0}.get(route,35)
        if hooks: ease-=15; reasons.append(f"install hooks {hooks}: wheel-only, avoid hooks")
        if nbytes>500_000_000: ease-=10; reasons.append(f"large clone {nbytes/1e9:.2f}GB")
        if not lic: ease-=8; reasons.append("no license recorded: verify before use")
        elif lic=="present_unclassified": ease-=4; reasons.append("license present unclassified: verify")
        wave1 = slug in WAVE1
        out.append(dict(artifact=slug,source=rs[0]["source"],names=names[:6],kinds=kinds,
            record_count=len(rs),idxs=sorted(r["idx"] for r in rs),category=cat,benefit=benefit,
            activation_ease=max(ease,0),route=route,pip_package=pip,license=lic,clone_bytes=nbytes,
            entrypoint_types=entry,vet_flags=flags,install_hooks=hooks,
            status="excluded_wave1_running_elsewhere" if wave1 else ("partial_weights_excluded" if partial else "quarantined"),
            description=desc[:300],score_reasons=reasons,
            wave_u1_score=round(benefit*0.75+max(ease,0)*0.25,1)))
    ranked=sorted([o for o in out if not o["status"].startswith("excluded")],
                  key=lambda o:(-o["benefit"],-o["activation_ease"],o["artifact"]))
    for i,o in enumerate(ranked,1): o["rank"]=i
    with OUT.open("w") as f:
        for o in ranked: f.write(json.dumps(o)+"\n")
    print(json.dumps(dict(records=len(rows),unique_artifacts=len(groups),queue=len(ranked),
        excluded_wave1=[o["artifact"] for o in out if o["status"].startswith("excluded")],
        partial_weights_artifacts=sum(1 for o in ranked if o["status"]=="partial_weights_excluded"),
        by_category=dict(collections.Counter(o["category"] for o in ranked).most_common()),
        by_route=dict(collections.Counter(o["route"] for o in ranked).most_common())),indent=1))
    for o in ranked[:35]:
        print(f"{o['rank']:3} ben={o['benefit']:3} ease={o['activation_ease']:3} u1={o['wave_u1_score']:5} {o['route']:14} {o['artifact']} recs={o['record_count']}")
if __name__=="__main__": main()
