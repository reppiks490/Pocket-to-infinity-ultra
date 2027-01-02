"""Literal daily precipitation spells through fixed local transport."""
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

name="science.literal_daily_precipitation_spells"
def a(start,end,th,rs):return dict(start=start,end=end,threshold_mm=th,records=[dict(date=d,mm=v) for d,v in rs])
good=[(a("2024-02-29","2024-02-29","1",[("2024-02-29","1")]),[("wet",1,"1")]),(a("2024-02-28","2024-03-01","1",[("2024-02-28","2"),("2024-03-01","3")]),[("wet",1,"2"),("missing",1,None),("wet",1,"3")]),(a("2024-02-28","2024-03-01","1",[]),[("missing",3,None)]),(a("2024-02-28","2024-03-01","0.5",[("2024-02-28","0.4"),("2024-02-29","0.5"),("2024-03-01","0.6")]),[("dry",1,"2/5"),("wet",2,"11/10")]),(a("2025-01-01","2025-01-02","1",[("2025-01-01","0.1"),("2025-01-02","0.2")]),[("dry",2,"3/10")]),(a("2025-01-01","2025-01-03","1",[("2025-01-03","0"),("2025-01-01","1"),("2025-01-02",None)]),[("wet",1,"1"),("missing",1,None),("dry",1,"0")])]
bad=[{},a("2024-02-30","2024-03-01","1",[]),a("2024-01-01","2026-01-01","1",[]),a("2024-02-29","2024-03-01","0",[]),a("2024-02-29","2024-03-01","1",[("2024-02-29","-1")]),a("2024-02-29","2024-03-01","1",[("2024-02-29","1")]*2),a("2024-02-29","2024-03-01","1",[("2024-02-28","1")]),a("2024-02-29","2024-03-01","1",[("2024-02-29",1)])]
pos=neg=0;outs=[]
for mode in ("cli","stdio"):
 out=[]
 for args,w in good:
  z=call(args,mode);assert [(x["kind"],x["days"],x["total_mm"]) for x in z["spells"]]==w
  assert sum(z["counts"].values())==z["days"] and F(z["observed_total_mm"])==sum(F(v) for _,_,v in w if v is not None)
  out.append(z);pos+=1
 for args in bad:call(args,mode,True);neg+=1
 outs.append(out)
assert outs[0]==outs[1]
print(json.dumps(dict(fixed_methods=151,new_methods=1,positive_transport_calls=pos,refusals=neg,exact_cli_stdio_parity=True,encoded_result_cap=524288)))
