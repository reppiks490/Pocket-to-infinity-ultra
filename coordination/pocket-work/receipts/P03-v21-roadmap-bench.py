"""Independent synthetic workload for exact reviewed native v21."""
import pathlib,sys,json,subprocess,hashlib,csv,io,datetime,itertools
from collections import Counter
from fractions import Fraction
BASE=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())]
def call(n,a,m,refused=False):
 if m=="cli":
  p=subprocess.run(BASE+["call",n],input=json.dumps(a),capture_output=True,text=True,timeout=30)
  if refused:assert p.returncode!=0 and not p.stdout;return
  assert p.returncode==0,p.stderr;return json.loads(p.stdout)
 qs=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":n,"arguments":a}}]
 p=subprocess.run(BASE+["mcp"],input="".join(json.dumps(q)+"\n" for q in qs),capture_output=True,text=True,timeout=30,check=True)
 init,res=map(json.loads,p.stdout.splitlines());assert init["result"]["serverInfo"]["version"]=="21.0.0"
 if refused:assert res["error"]["code"]==-32602;return
 return json.loads(res["result"]["content"][0]["text"])
S="study.roadmap_observation";C="data.roadmap_observation_csv"
tasks=[{"id":f"T{i:02}","title":f"Original task {i}","owner":"Team A" if i%2==0 else "ＴＥＡＭ A","days":30,"depends":[] if i==0 else [f"T{i-1:02}"]} for i in range(40)]
obs=[]
for i,t in enumerate(tasks):
 typ=i%6
 if typ:obs.append({"id":t["id"],**({} if typ==1 else {"reported_days":{2:None,3:-1,4:0,5:31}[typ]})})
a={"plan":{"start":"2027-12-30","holidays":["2027-12-31","2028-02-29"],"tasks":tasks},"observations":obs}
start=datetime.date.fromisoformat(a["plan"]["start"])
holidays={datetime.date.fromisoformat(d) for d in a["plan"]["holidays"]}
dates=list(itertools.islice((d for i in itertools.count() if (d:=start+datetime.timedelta(days=i)).weekday()<5 and d not in holidays),1200))
reports=[]
pos=neg=0
for mode in ("cli","stdio"):
 r=call(S,a,mode);x=call(C,a,mode);pos+=2
 assert r["modeled_workdays"]==r["modeled_lower_bound_days"]==1200
 assert len(r["owner_groups"])==1
 assert [t["planned_start"] for t in r["tasks"]]==[dates[30*i].isoformat() for i in range(40)]
 assert [t["planned_finish"] for t in r["tasks"]]==[dates[30*i+29].isoformat() for i in range(40)]
 assert all(t["model_wait_days"]==0 for t in r["tasks"])
 expected=Counter(["not_supplied","missing_value","reported_null","invalid","recorded_zero","recorded_positive"][i%6] for i in range(40))
 q=r["summary"];assert q["states"]==expected and q["observed_tasks"]==12 and q["coverage_fraction"]=="3/10"
 assert (q["planned_days_all"],q["planned_days_matched"],q["reported_days"],q["variance_days"])==(1200,360,186,-174)
 raw=x["csv"].encode("utf8");assert hashlib.sha256(raw).hexdigest()==x["sha256"] and len(raw)==x["bytes"]
 rows=list(csv.DictReader(io.StringIO(x["csv"],newline=""),strict=True));assert len(rows)==72
 for row,t in zip(rows[-40:],r["tasks"]):
  assert row["id"]=="s:"+t["id"] and row["planned_start"]=="s:"+t["planned_start"] and row["planned_finish"]=="s:"+t["planned_finish"]
  assert row["reported_days"]==("n:" if t["reported_days"] is None else "i:"+str(t["reported_days"]))
 for bad in [dict(a,observations=[{"id":"T00"},{"id":"T00"}]),dict(a,plan=dict(a["plan"],start="9999-12-31")),dict(a,plan=dict(a["plan"],tasks=tasks+[tasks[0]])),dict(a,observations=[{"id":"unknown"}])]:
  for name in (S,C):call(name,bad,mode,True);neg+=1
 reports.append((r,x))
assert reports[0]==reports[1]
print(json.dumps({"fixed_methods":84,"task_count":40,"workdays":1200,"holiday_controls":2,"actual_reported":186,"matched_plan":360,"observed_tasks":12,"positive":pos,"refusals":neg,"exact_parity":True,"finish":dates[-1].isoformat()}))
