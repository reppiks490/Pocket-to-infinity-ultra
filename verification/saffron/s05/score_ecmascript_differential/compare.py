"""Fixed synthetic weighted-score Python/Node differential; no host dispatch."""
import copy,hashlib,json,random,subprocess,sys
from pathlib import Path
from fractions import Fraction
P=Path(__file__).resolve().parent
PINS={
"score_coverage.mjs":"f3da9786530c874ded2faeb34cd308eb6143d19a168c01471095e593149f8e44",
"score_coverage.py":"ef751bafb9c961d667b56cadbe1944bf639513cb9eb067ca50113b5f9664c604",
"score_round.mjs":"597d4f9ca6fbb8d7761f7a07af56adf02a7658b21a508fbfd1906b7f13e357ec",
"score_round.py":"1366d051d8b09591711c2c4aba6513b6548fcb9abac5099ebc3eec83ef6e7618"}
for path,sha in PINS.items():assert hashlib.sha256((P/path).read_bytes()).hexdigest()==sha,path
from score_coverage import audit
rng=random.Random(43105)
def fixture(items,obs,threshold="50",places=2,mode="half_even"):
    return dict(items=items,observations=obs,threshold_percent=threshold,places=places,mode=mode)
cases=[]
for i in range(120):
    items=[dict(id=f"R{k:03}",maximum=rng.choice([1,2,7,16,32,99,10**12]),weight=rng.choice([1,2,11,10**9])) for k in range(i%14)]
    obs=[]
    for x in items:
        v=rng.randrange(12)
        if v==0:continue
        if v==1:obs.append(dict(id=x["id"]));continue
        earned=[None,"","\u001c","\u00a0","\ufeff",False,-1,"2",x["maximum"]+1,rng.randrange(x["maximum"]+1)][v-2]
        obs.append(dict(id=x["id"],earned=earned))
    rng.shuffle(items);rng.shuffle(obs)
    cases.append((f"mix-{i:03}",fixture(items,obs,rng.choice(["0","100","50","33.333333333333","6.25","99.999999999999"]),i%7,"half_up" if i%2 else "half_even"),True))
for i,s in enumerate(["\u0085","\u001f","\u1680","\u2007","\u2028","\u202f","\u3000","\ufeff","\u200b","\u00a0\ufeff","\x00","x\n"]):
    cases.append((f"space-{i}",fixture([dict(id="K",maximum=2,weight=1)],[dict(id="K",earned=s)]),True))
max_items=[dict(id=f"X{i:03}",maximum=10**12,weight=10**9) for i in range(500)]
cases.append(("max",fixture(max_items,[dict(id=x["id"],earned=500000000000) for x in max_items]),True))
for i in range(21):
    a=fixture([dict(id="A",maximum=32,weight=1)],[dict(id="A",earned=i)],"6.25",i%3)
    cases.append((f"tie-{i}",a,True))
base=fixture([dict(id="A",maximum=10,weight=2)],[dict(id="A",earned=5)])
bad=[]
for field,values in [("places",[-1,7,False]),("mode",["up",None]),("threshold_percent",["00","101","1e1","5\n",82])]:
    for v in values:bad.append(dict(base,**{field:v}))
bad += [dict(base,items=[base["items"][0]]*2),dict(base,observations=[base["observations"][0]]*2),dict(base,observations=[dict(id="B")]),dict(base,observations=[dict(id="A",earned=[])]),dict(base,observations=[dict(id="A",earned="a"*129)]),dict(base,items=max_items+[dict(id="LAST",maximum=1,weight=1)]),dict(base,items=[dict(id="A",maximum=0,weight=1)])]
cases.extend((f"invalid-{i}",a,False) for i,a in enumerate(bad))
inputs=[a for _,a,_ in cases]
out=subprocess.run(["node",str(P/"compare_node.mjs")],input=json.dumps(inputs),text=True,encoding="utf-8",capture_output=True,check=True,timeout=30)
js=json.loads(out.stdout)
assert len(js)==len(cases)
rows=[];statuses={};wrong_detected=0
for (name,a,valid),observed in zip(cases,js):
    try: actual={"accepted":True,"report":audit(a)}
    except ValueError: actual={"accepted":False}
    assert actual==observed,(name,actual,observed)
    assert actual["accepted"] is valid,name
    if valid:
        report=actual["report"];s=report["summary"]
        if s["total_weight"]:
            low=Fraction(s["lower_percent"]);high=Fraction(s["upper_percent"])
            assert low<=high
            known=Fraction(0);den=0;total=0
            for row in report["items"]:
                total+=row["weight"];statuses[row["status"]]=statuses.get(row["status"],0)+1
                if row["status"]=="observed":
                    known+=Fraction(row["observation"]["earned"],row["maximum"])*row["weight"];den+=row["weight"]
            assert low==known*100/total and high==(known+total-den)*100/total
            wrong=known*100/den if den else None
            if wrong is not None and wrong!=low:wrong_detected+=1
        digest=hashlib.sha256(json.dumps(report,sort_keys=True,ensure_ascii=True,separators=(",",":")).encode()).hexdigest()
    else:digest=None
    rows.append(dict(id=name,accepted=valid,report_sha256=digest))
assert wrong_detected>0
print(json.dumps(dict(cases=len(rows),accepted=sum(x["accepted"] for x in rows),refused=sum(not x["accepted"] for x in rows),mismatches=0,observed_row_states=statuses,wrong_denominator_detected=wrong_detected,python=sys.version.split()[0],node=subprocess.check_output(["node","--version"],text=True).strip(),pins=PINS,rows=rows),indent=2,sort_keys=True))
