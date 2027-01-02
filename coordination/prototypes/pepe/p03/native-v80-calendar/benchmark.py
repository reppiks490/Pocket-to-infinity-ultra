"""Independent native v80 partition invariants."""
import json,sys,pathlib,subprocess,random,itertools,hashlib
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())]
name="calendar.explicit_445_reporting_preview"
def call(a,mode,bad=False):
 if mode=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert not r.returncode,r.stderr;return json.loads(r.stdout)
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":a}}]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="80.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
from datetime import date,timedelta
rng=random.Random(1618)
cases=[]
for i in range(12):
 start=date.fromordinal(rng.randrange(date(1900,1,1).toordinal(),date(2100,1,1).toordinal()));w=52+i%2
 offsets=[0,7*w-1]+[rng.randrange(7*w) for j in range(24)]
 cases.append((start,w,offsets))
def args(start,w,off):return dict(year_start=start.isoformat(),weeks=w,dates=[(start+timedelta(days=i)).isoformat() for i in off])
positive=negative=checks=0;receipts=[]
for mode in ("cli","stdio"):
 out=[]
 for start,w,off in cases:
  a=call(args(start,w,off),mode);b=call(args(start+timedelta(days=7),w,off),mode)
  assert a["weeks"]==b["weeks"]==w
  for u,v in zip(a["mappings"],b["mappings"]):
   assert dict(u,date=v["date"])==v;checks+=1
   assert (date.fromisoformat(v["date"])-date.fromisoformat(u["date"])).days==7;checks+=1
  for u,v in zip(a["periods"],b["periods"]):
   assert dict(u,start=v["start"],end=v["end"])==v;checks+=1
   for k in ("start","end"):assert (date.fromisoformat(v[k])-date.fromisoformat(u[k])).days==7;checks+=1
  positive+=2;out.extend([a,b])
 for a in ({},dict(year_start="2024-02-30",weeks=52,dates=[]),dict(year_start="2024-01-01",weeks=True,dates=[]),dict(year_start="2024-01-01",weeks=54,dates=[]),dict(year_start="2024-01-01",weeks=52,dates=["2023-12-31"]),dict(year_start="9999-12-31",weeks=52,dates=[])):
  call(a,mode,True);negative+=1
 receipts.append(out)
assert receipts[0]==receipts[1]
print(json.dumps(dict(positive=positive,expected_refusals=negative,independent_checks=checks,receipt_sha256=hashlib.sha256(json.dumps(receipts[0],sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest(),local_only=True,installed_host=False),sort_keys=True))
