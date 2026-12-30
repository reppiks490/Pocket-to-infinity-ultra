"""Independent reference cases, randomized exact set/digest logic and source-receipt replay."""
import json,random,sys,hashlib
from pathlib import Path
from collections import Counter
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'execution-bridge'))
from pocket_executor import Executor,digest
e=Executor(lambda *a:(_ for _ in ()).throw(AssertionError("Unexpected network")))
cases=[];rng=random.Random(8203)
ID=lambda n:{"kind":"pmid","value":str(n)}
key=lambda n:"pmid:"+str(n)
ts=lambda n:f"2026-01-{n:02}T00:00:00Z"
def run(route,args):
 p=e.run(route,args,"plan");assert p["status"]=="READY_TO_TEST" and not p["attempted"],p
 x=e.run(route,args,"execute");assert x["status"]=="EXECUTED",x
 cases.append({"route":route,"arguments":args,"expected_status":"EXECUTED","expected":x["result"]});return x["result"]
def reject(route,args):
 for mode in ("plan","execute"):
  x=e.run(route,args,mode);assert x["status"]=="REFUSED" and not x["attempted"],x
 cases.append({"route":route,"arguments":args,"expected_status":"REFUSED"})
route="research.citation_chronology"
dates=[
 ("2024-02-29","2024-02-28","cited_declared_before_citing"),
 ("2024-02","2024-03","cited_declared_after_citing"),
 ("2024","2024-03","overlapping_or_equal_publication_intervals"),
 ("2024-01-01T12:00:00Z","2024-01-01T12:00:00Z","overlapping_or_equal_publication_intervals"),
 ("2024-01-01T12:00:00Z","2024-01-01T12:00:01Z","cited_declared_after_citing"),
 ("2024-01-01T12:00:01Z","2024-01-01T12:00:00Z","cited_declared_before_citing"),
 (None,"2024","missing_publication_date"),("2024",None,"missing_publication_date")]
for a,b,w in dates:
 r=run(route,{"citations":[{"citing":ID(1),"cited":ID(2),"citing_published":a,"cited_published":b}]});assert r["citations"][0]["status"]==w
for n in range(50):
 a,b=rng.randint(1,28),rng.randint(1,28)
 r=run(route,{"citations":[{"citing":ID(1),"cited":ID(2),"citing_published":ts(a),"cited_published":ts(b)}]})
 assert r["citations"][0]["status"]==("cited_declared_before_citing" if b<a else "cited_declared_after_citing" if b>a else "overlapping_or_equal_publication_intervals")
r=run(route,{"citations":[{"citing":ID(1),"cited":ID(1),"citing_published":None,"cited_published":None}]});assert r["citations"][0]["status"]=="self_citation"
route="research.source_agreement"
for _ in range(60):
 records=[(rng.randint(1,3),rng.choice(["source-a","source-b","source-c"]),rng.randint(1,6),rng.choice("abc")*64) for _ in range(rng.randint(1,30))]
 obs=[{"identifier":ID(n),"source":s,"observed_at":ts(t),"sha256":d} for n,s,t,d in records]
 result=run(route,{"cutoff":ts(4),"observations":obs});assert result["after_cutoff_indices"]==[i for i,r in enumerate(records) if r[2]>4]
 expected=[]
 for n in sorted({r[0] for r in records if r[2]<=4}):
  sources=[];dig=set()
  for s in sorted({r[1] for r in records if r[0]==n and r[2]<=4}):
   observed=[(i,t,d) for i,(k,src,t,d) in enumerate(records) if k==n and src==s and t<=4]
   newest=max(t for i,t,d in observed)
   latest=[(i,d) for i,t,d in observed if t==newest];ds=sorted({d for i,d in latest});dig.update(ds)
   sources.append({"source":s,"latest_observed_at":ts(newest),"digests":ds,"indices":[i for i,d in latest],"earlier_observations":len(observed)-len(latest)})
  expected.append({"identifier":key(n),"status":"conflicting_latest_observations" if len(dig)>1 else "matching_multiple_source_labels" if len(sources)>1 else "single_source_label","sources":sources})
 assert result["works"]==expected
route="research.query_overlap"
snap=lambda s,values:{"source":s,"query_id":"fixture","observed_at":ts(1),"identifiers":[ID(n) for n in values]}
for _ in range(60):
 l=[rng.randint(1,8) for _ in range(rng.randint(0,20))];r=[rng.randint(1,8) for _ in range(rng.randint(0,20))]
 x=run(route,{"left":snap("a",l),"right":snap("b",r)})
 a,b=set(l),set(r);assert x["intersection"]==sorted(map(key,a&b)) and x["left_only"]==sorted(map(key,a-b)) and x["right_only"]==sorted(map(key,b-a))
 assert x["jaccard"]==({"numerator":len(a&b),"denominator":len(a|b)} if a|b else None)
 for side,v in (("left",l),("right",r)):
  assert x[side]["unique"]==len(set(v)) and x[side]["mentions"]==len(v)
  assert x[side]["duplicates"]==[{"identifier":key(k),"indices":[i for i,n in enumerate(v) if n==k]} for k,c in sorted(Counter(v).items()) if c>1]
# Replay exact authorized existing Europe PMC observed metadata, without fabricating observation timestamps.
receipts=json.loads((root/"p08-evidence/live-provider-receipts.json").read_text())
for r in receipts.values():assert r["evidence_grade"]=="observed_public_rest" and digest(r["result"])==r["result_sha256"]
r=receipts["europepmc"]["result"]["records"][0];seed=ID(int(r["id"]));year=str(r["pubYear"])
edges=[]
for row in receipts["citations"]["result"]["records"]:
 if row.get("source")=="MED" and row.get("id"):
  edges.append({"citing":ID(int(row["id"])),"cited":seed,"citing_published":str(row["pubYear"]) if row.get("pubYear") else None,"cited_published":year})
x=run("research.citation_chronology",{"citations":edges})
assert len(x["citations"])==len(edges) and all(z["status"]=="cited_declared_before_citing" for z in x["citations"])
for route,args in [
 ("research.citation_chronology",{"citations":[{"citing":ID(1),"cited":ID(2),"citing_published":"2023-02-29","cited_published":"2024"}]}),
 ("research.citation_chronology",{"citations":[{"citing":ID(1),"cited":ID(2),"citing_published":"2024-02","cited_published":"2024-13"}]}),
 ("research.citation_chronology",{"citations":[]}),
 ("research.citation_chronology",{"citations":[{"citing":ID(0),"cited":ID(2),"citing_published":None,"cited_published":None}]}),
 ("research.source_agreement",{"cutoff":ts(1),"observations":[{"identifier":ID(1),"source":"a","observed_at":ts(1),"sha256":"A"*64}]}),
 ("research.source_agreement",{"cutoff":ts(1),"observations":[{"identifier":ID(1),"source":"https://example.invalid","observed_at":ts(1),"sha256":"a"*64}]}),
 ("research.source_agreement",{"cutoff":"2026-01-01","observations":[]}),
 ("research.query_overlap",{"left":snap("a",list(range(1,102))),"right":snap("b",[])}),
 ("research.query_overlap",{"left":snap("a",[]),"right":dict(snap("b",[]),extra=1)}),
 ("research.query_overlap",{"left":snap("a",[]),"right":dict(snap("b",[]),observed_at="2026-01-01")})]:
 reject(route,args)
(root/"p08-v3-parity.json").write_text(json.dumps(cases,separators=(",",":")))
print("Independent exact oracle cases",sum(c["expected_status"]=="EXECUTED" for c in cases),"refusals",sum(c["expected_status"]=="REFUSED" for c in cases),"authorized historic receipt replay citations",len(edges))
