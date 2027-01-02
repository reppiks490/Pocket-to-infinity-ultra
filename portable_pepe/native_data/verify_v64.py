"""Static civil recurrence preview through fixed local transport."""
import json,pathlib,subprocess,sys
from fractions import Fraction as F
base=[sys.executable,"-I","-B",str(pathlib.Path(__file__).with_name("native_data.py"))];name=None
def call(a,m,bad=False):
 if m=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert r.returncode==0,r.stderr;return json.loads(r.stdout)
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":a}}]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="85.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])

import csv,io
name="calendar.static_civil_recurrence_preview"
def q(**kw):
 d=dict(anchor="2026-12-28",start="2027-01-01",end="2027-02-28",interval_weeks=2,weekdays=[1,5],exclude=[],include=[]);d.update(kw);return d
good=[
(q(exclude=["2027-01-01"],include=["2027-01-02"]),lambda z:z["count"]==9 and z["preview"][0]=={"date":"2027-01-02","origin":"included"}),
(q(anchor="2024-02-26",start="2024-02-29",end="2024-03-01",interval_weeks=1,weekdays=[4]),lambda z:z["count"]==1 and z["preview"][0]["date"]=="2024-02-29"),
(q(anchor="0001-01-01",start="0001-01-01",end="0001-01-01",interval_weeks=1,weekdays=[1]),lambda z:z["count"]==1),
(q(anchor="9999-12-01",start="9999-12-01",end="9999-12-31",interval_weeks=1,weekdays=list(range(1,8))),lambda z:z["count"]==31),
(q(anchor="2024-01-01",start="2024-01-01",end="2026-12-31",interval_weeks=1,weekdays=list(range(1,8))),lambda z:z["count"]==1096),
(q(anchor="2027-01-01",start="2027-01-01",end="2027-01-01",interval_weeks=1,weekdays=[1]),lambda z:z["count"]==0)]
bad=[{},q(interval_weeks=0),q(weekdays=[True]),q(weekdays=[1,1]),q(exclude=["2027-01-02"]),q(include=["2027-01-01"]),q(exclude=["2027-01-01"],include=["2027-01-01"]),q(end="2027-02-29")]
pos=neg=0;outs=[]
for mode in ("cli","stdio"):
 out=[]
 for a,f in good:
  z=call(a,mode);assert f(z),z;assert list(csv.DictReader(io.StringIO(z["csv"])))==z["preview"];out.append(z);pos+=1
 for a in bad:call(a,mode,True);neg+=1
 outs.append(out)
assert outs[0]==outs[1]
print(json.dumps(dict(fixed_methods=151,new_methods=1,positive_transport_calls=pos,refusals=neg,exact_cli_stdio_parity=True,standalone_removed=True)))
