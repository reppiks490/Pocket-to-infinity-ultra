"""Independent v42 sparse abstract coverage benchmark benchmark: no physical or external claims."""
import sys,pathlib,subprocess,json,random
from fractions import Fraction as F
from collections import Counter
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())];name="math.abstract_layout_coverage"
def call(a,mode,bad=False):
 if mode=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a),text=True,capture_output=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert r.returncode==0,r.stderr;return json.loads(r.stdout)
 q=[dict(jsonrpc="2.0",id=1,method="initialize",params={"protocolVersion":"2025-11-25"}),dict(jsonrpc="2.0",id=2,method="tools/call",params={"name":name,"arguments":a})]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),text=True,capture_output=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="42.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
from decimal import Decimal,localcontext,ROUND_HALF_UP
from collections import defaultdict,Counter
rng=random.Random(42123);fields=pos=neg=totalcomplete=0
for j in range(12):
 n=j%5;matrix=[["0","0","3"],["0","0","1"]] if j%3==0 else [["1","2","1/3"],["0","1","-1/2"]]
 a,b,t=map(F,matrix[0]);c,d,u=map(F,matrix[1]);items=[];expect=[]
 for i in range(64):
  r={"id":f"R{i:02d}"};st={};vl={}
  for k in ("x","y"):
   s=["absent","null","blank","invalid","observed"][(j+i+(k=="y"))%5] if i<40 or j%4==0 else "observed"
   st[k]=s
   if s=="observed":vl[k]=F(rng.randrange(-300,301),1000);r[k]=str(vl[k])
   elif s!="absent":r[k]=None if s=="null" else " \t" if s=="blank" else 0 if i%2 else False
  expect.append((st,vl));items.append(r)
 q=dict(matrix=matrix,items=items,places=n,mode="half_up");prev=None
 for mode in ("cli","stdio"):
  r=call(q,mode);pos+=1;states={k:Counter() for k in ("x","y")};groups=defaultdict(list);exact={}
  for raw,(st,vl),row in zip(items,expect,r["records"]):
   assert row["id"]==raw["id"];fields+=1
   for k in ("x","y"):
    states[k][st[k]]+=1;assert row[k+"_state"]==st[k] and row[k]==(str(vl[k]) if k in vl else None)
    assert row[k+"_raw_json"]==(json.dumps(raw[k],ensure_ascii=True,sort_keys=True,separators=(",",":")) if k in raw else None);fields+=3
   if len(vl)==2:
    x,y=vl["x"],vl["y"];z=(a*x+b*y+t,c*x+d*y+u);exact[raw["id"]]=z
    with localcontext() as ctx:
     ctx.prec=180
     ld=[(Decimal(v.numerator)/Decimal(v.denominator)).quantize(Decimal(1).scaleb(-n),rounding=ROUND_HALF_UP) for v in z]
     label=tuple(format(abs(v) if not v else v,"f") for v in ld)
    groups[label].append(raw["id"]);assert tuple(map(F,row["transformed"]))==z and row["display"]==list(label) and tuple(map(F,row["display_minus_exact"]))==(F(label[0])-z[0],F(label[1])-z[1]);fields+=3
   else:assert row["transformed"] is row["display"] is row["display_minus_exact"] is None;fields+=3
  assert r["complete"]==len(exact) and r["incomplete"]==64-len(exact) and r["declared"]==64
  assert r["coordinate_states"]=={k:{s:states[k][s] for s in ("absent","null","blank","invalid","observed")} for k in ("x","y")}
  assert r["display_collisions"]==[dict(display=list(k),ids=v) for k,v in groups.items() if len({exact[i] for i in v})>1]
  assert r["distinct_exact_points"]==len(set(exact.values())) and r["distinct_display_points"]==len(groups);fields+=7
  if prev is not None:assert prev==r
  else:totalcomplete+=len(exact)
  prev=r
for mode in ("cli","stdio"):
 for bad in [dict(q,items=[]),dict(q,items=[{"id":"a","x":[],"y":"0"}]),dict(q,items=[{"id":"a","x":{},"y":"0"}]),dict(q,items=[{"id":"a","x":9007199254740992,"y":"0"}]),dict(q,items=[{"id":"a"}]*2)]:call(bad,mode,True);neg+=1
print(json.dumps(dict(workloads=12,records=768,complete_records=totalcomplete,field_assertions=fields,positive=pos,refusals=neg,local_only=True,external_host=False,scope="synthetic sparse scalar observations")))
