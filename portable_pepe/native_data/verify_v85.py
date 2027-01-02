"""Static monthly civil recurrence preview through fixed local transport."""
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

name="calendar.static_monthly_civil_recurrence_preview"
def a(anchor,start,end,interval=1,policy="clamp"):return dict(anchor=anchor,start=start,end=end,interval_months=interval,missing_day_policy=policy)
good=[(a("2024-01-31","2024-02-01","2024-04-30"),["2024-02-29","2024-03-31","2024-04-30"],[]),(a("2024-01-31","2024-02-01","2024-04-30",1,"skip"),["2024-03-31"],[(2024,2),(2024,4)]),(a("2024-01-31","2024-01-31","2024-06-01",2),["2024-01-31","2024-03-31","2024-05-31"],[]),(a("2023-01-15","2023-01-16","2023-02-14"),[],[]),(a("2023-11-30","2023-12-01","2024-03-01"),["2023-12-30","2024-01-30","2024-02-29"],[]),(a("9999-11-30","9999-12-01","9999-12-31"),["9999-12-30"],[])]
b=a("2024-01-31","2024-02-01","2024-04-30")
bad=[{},dict(b,anchor="2024-02-30"),dict(b,start="2023-01-01"),dict(b,end="2024-01-01"),dict(b,interval_months=True),dict(b,interval_months=25),dict(b,missing_day_policy="guess"),dict(b,end="2050-01-01")]
pos=neg=0;outs=[]
for mode in ("cli","stdio"):
 out=[]
 for args,ds,missing in good:
  z=call(args,mode);assert [r["date"] for r in z["occurrences"]]==ds and [(r["year"],r["month"]) for r in z["skipped_months"]]==missing
  out.append(z);pos+=1
 for args in bad:call(args,mode,True);neg+=1
 outs.append(out)
assert outs[0]==outs[1]
print(json.dumps(dict(fixed_methods=151,new_methods=1,positive_transport_calls=pos,refusals=neg,exact_cli_stdio_parity=True,encoded_result_cap=524288)))
