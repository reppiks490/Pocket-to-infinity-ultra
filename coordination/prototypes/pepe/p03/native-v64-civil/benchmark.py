"""Fresh-process static civil recurrence workloads, no calendar writes."""
import json,sys,subprocess,pathlib,random,hashlib,datetime as dt,csv,io
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())]
name="calendar.static_civil_recurrence_preview"
D=dt.date
def q(a,s,e,k,ds,omit=[],extra=[]):return dict(anchor=a,start=s,end=e,interval_weeks=k,weekdays=ds,exclude=omit,include=extra)
cases=[q("0001-01-01","0001-01-01","0003-12-31",1,list(range(1,8))),q("2024-01-01","2024-01-01","2026-12-31",1,list(range(1,8))),q("2024-01-01","2024-01-01","2026-12-31",2,[1,3,5],["2024-01-01"],["2024-01-02"]),q("9999-01-01","9999-01-01","9999-12-31",1,[1,7]),q("2024-02-26","2024-02-29","2024-03-01",1,[4]),q("2020-01-01","2020-12-31","2022-12-30",52,[1,7])]
def call(a,mode,bad=False):
 if mode=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert r.returncode==0,r.stderr;return json.loads(r.stdout)
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":a}}]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="64.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
def fields(x):
 if isinstance(x,dict):return sum(fields(y) for y in x.values())
 if isinstance(x,list):return sum(fields(y) for y in x)
 return 1



def oracle(x):
 a,s,e=map(lambda k:D.fromisoformat(x[k]).toordinal(),("anchor","start","end"));origin=((a-1)//7)*7+1
 slots={origin+7*j+i-1 for j in range(0,(e-origin)//7+1,x["interval_weeks"]) for i in x["weekdays"]};b={D.fromordinal(t).isoformat() for t in slots if s<=t<=e}
 omit,extra=set(x["exclude"]),set(x["include"]);return b,[dict(date=d,origin="included" if d in extra else "regular") for d in sorted((b-omit)|extra)]
positive=negative=checks=0;receipts=[]
for mode in ("cli","stdio"):
 results=[]
 for a in cases:
  z=call(a,mode);b,w=oracle(a);assert z["preview"]==w and list(csv.DictReader(io.StringIO(z["csv"])))==w;checks+=4*len(w)+2
  assert z["base_count"]==len(b) and z["count"]==len(w) and z["excluded_count"]==len(a["exclude"]) and z["included_count"]==len(a["include"]);checks+=4
  positive+=1;results.append(z)
 for change in (dict(interval_weeks=53),dict(weekdays=[1,1]),dict(exclude=["2024-02-27"]),dict(include=["2024-02-29"]),dict(end="2024-02-30"),dict(start="2024-02-25")):
  call(dict(cases[4],**change),mode,True);negative+=1
 receipts.append(results)
assert receipts[0]==receipts[1]
print(json.dumps(dict(positive=positive,expected_refusals=negative,independent_field_checks=checks,sha256=hashlib.sha256(json.dumps(receipts[0],sort_keys=True,separators=(",",":")).encode()).hexdigest(),local_only=True,installed_host=False),sort_keys=True))
