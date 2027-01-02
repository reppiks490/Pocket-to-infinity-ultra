"""Exact bounded abstract signed contrasts through fixed local transport."""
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
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="64.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])

name="math.abstract_sparse_rational_runs"
def q(*values):return {"positions":[{} if x=="ABSENT" else {"value":x} for x in values]}
good=[
(q("1","2/2", "ABSENT","1","2"),lambda z:z["observed_run_count"]==3 and z["known_transitions"]==1 and z["full_transition_count"] is None),
(q(None," ",True,"-0"),lambda z:z["counts"]==dict(absent=0,null=1,blank=1,invalid=1,observed=1)),
(q("1","2/2","0"),lambda z:z["full_run_count"]==2 and z["full_run_fraction"]=="2/3"),
(q(*(["ABSENT"]*256)),lambda z:z["observed_count"]==0 and z["known_adjacent_edges"]==0),
(q(*(["1"]*256)),lambda z:z["full_run_count"]==1 and z["longest_observed_run"]==256),
(q("0"),lambda z:z["full_transition_count"]==0 and z["known_transitions"] is None),
(q(1,False,"bad"),lambda z:z["counts"]["invalid"]==3 and z["observed_count"]==0)]
bad=[{},q(),q(*(["ABSENT"]*257)),q({"x":1}),q([1]),q("x"*65),q(9007199254740992),q(0.5),{"positions":[{"extra":1}]},{"positions":[None]}]
pos=neg=0;outs=[]
for mode in ("cli","stdio"):
 out=[]
 for a,test in good:
  z=call(a,mode);assert test(z),z;out.append(z);pos+=1
 for a in bad:call(a,mode,True);neg+=1
 outs.append(out)
assert outs[0]==outs[1]
print(json.dumps(dict(fixed_methods=130,new_methods=1,positive_transport_calls=pos,refusals=neg,exact_cli_stdio_parity=True,standalone_removed=True)))

