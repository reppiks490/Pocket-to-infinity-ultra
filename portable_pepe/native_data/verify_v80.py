"""Reversible typed grid coordinate interchange through fixed local transport."""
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
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="82.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])

name="calendar.explicit_445_reporting_preview"
from datetime import date,timedelta
def a(w,offsets,start="2024-02-29"):return dict(year_start=start,weeks=w,dates=[(date.fromisoformat(start)+timedelta(days=x)).isoformat() for x in offsets])
good=[(a(52,[]),[]),(a(52,[0,27,28]),[1,1,2]),(a(52,[55,56,90,91]),[2,3,3,4]),(a(53,[363,364,370]),[12,12,12]),(a(52,[181,182,272,273]),[6,7,9,10]),(a(52,[0,363],"2000-01-01"),[1,12])]
bad=[{},dict(a(52,[]),year_start="2024-02-30"),dict(a(52,[]),weeks=True),dict(a(52,[]),weeks=54),a(52,[-1]),dict(a(52,[]),year_start="9999-12-31"),dict(a(52,[]),dates=["2024-02-29"]*367),dict(a(52,[]),year_start="2024-2-29")]
pos=neg=0;outs=[]
for mode in ("cli","stdio"):
 out=[]
 for args,p in good:
  z=call(args,mode);assert [v["period"] for v in z["mappings"]]==p and len(z["periods"])==12 and z["weeks"]==args["weeks"]
  assert z["periods"][-1]["last_week"]==args["weeks"]
  assert z["year_end"]==(date.fromisoformat(args["year_start"])+timedelta(days=7*args["weeks"]-1)).isoformat()
  out.append(z);pos+=1
 for args in bad:call(args,mode,True);neg+=1
 outs.append(out)
assert outs[0]==outs[1]
print(json.dumps(dict(fixed_methods=148,new_methods=1,positive_transport_calls=pos,refusals=neg,exact_cli_stdio_parity=True,encoded_result_cap=524288)))
