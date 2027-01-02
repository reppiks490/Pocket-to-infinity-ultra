"""Independent native v82 precipitation conservation and time translation."""
import json,sys,pathlib,subprocess,random,itertools,hashlib
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())]
name="science.literal_daily_precipitation_spells"
def call(a,mode,bad=False):
 if mode=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert not r.returncode,r.stderr;return json.loads(r.stdout)
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":a}}]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="82.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
from datetime import date,timedelta
from fractions import Fraction as F
rng=random.Random(1626)
def a(start,values,threshold):
 end=start+timedelta(days=len(values)-1)
 rows=[dict(date=(start+timedelta(days=i)).isoformat(),mm=None if v is None else f"{v//100}.{v%100:02d}") for i,v in enumerate(values) if v is not None or i%2]
 rng.shuffle(rows)
 return dict(start=start.isoformat(),end=end.isoformat(),threshold_mm=f"{threshold//100}.{threshold%100:02d}",records=rows)
cases=[]
for i in range(12):
 start=date(2024,2,20)+timedelta(days=i);th=20+i*10;vs=[rng.choice([None,0,th-1,th,th+1,300]) for j in range(30+i)]
 x=a(start,vs,th);y=a(start+timedelta(days=400),vs,th);cases.append((x,y,vs,th))
positive=negative=checks=0;receipts=[]
for mode in ("cli","stdio"):
 out=[]
 for a1,a2,vs,th in cases:
  x=call(a1,mode);y=call(a2,mode)
  for z in (x,y):
   assert z["days"]==len(vs);assert z["counts"]==dict(wet=sum(v is not None and v>=th for v in vs),dry=sum(v is not None and v<th for v in vs),missing=vs.count(None));checks+=4
   assert F(z["observed_total_mm"])==F(sum(v for v in vs if v is not None),100);checks+=1
   cursor=0
   for k in z["spells"]:
    block=vs[cursor:cursor+k["days"]]
    assert len(block)==k["days"] and all(("missing" if v is None else "wet" if v>=th else "dry")==k["kind"] for v in block)
    assert k["total_mm"] is None if k["kind"]=="missing" else F(k["total_mm"])==F(sum(block),100)
    cursor+=k["days"];checks+=2
   assert cursor==len(vs);checks+=1
  assert x["counts"]==y["counts"] and x["observed_total_mm"]==y["observed_total_mm"];checks+=2
  assert len(x["spells"])==len(y["spells"]);checks+=1
  for k,l in zip(x["spells"],y["spells"]):
   assert (k["kind"],k["days"],k["total_mm"])==(l["kind"],l["days"],l["total_mm"])
   assert (date.fromisoformat(l["start"])-date.fromisoformat(k["start"])).days==400 and (date.fromisoformat(l["end"])-date.fromisoformat(k["end"])).days==400;checks+=5
  positive+=2;out.extend([x,y])
 b=dict(start="2024-02-29",end="2024-03-01",threshold_mm="1",records=[])
 for q in ({},dict(b,end="2024-01-01"),dict(b,threshold_mm="0"),dict(b,records=[dict(date="2024-02-29",mm="-1")]),dict(b,records=[dict(date="2024-02-29",mm="1")]*2),dict(b,records=[dict(date="2024-02-28",mm="0")])):
  call(q,mode,True);negative+=1
 receipts.append(out)
assert receipts[0]==receipts[1]
print(json.dumps(dict(positive=positive,expected_refusals=negative,independent_checks=checks,receipt_sha256=hashlib.sha256(json.dumps(receipts[0],sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest(),local_only=True,installed_host=False),sort_keys=True))
