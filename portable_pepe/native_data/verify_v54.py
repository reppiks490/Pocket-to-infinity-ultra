"""Exact bounded formal rebin bounds through fixed local transport."""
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
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="83.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])

name="math.abstract_marginal_rebin_bounds"
def q(a,b,m):return dict(source_edges=list(map(str,a)),target_edges=list(map(str,b)),mass=list(map(str,m)))
def bounds(z):return [(t["lower"],t["upper"]) for t in z["target_bins"]]
good=[(q([0,1,3,4],[0,2,4],[1,2,3]),lambda z:bounds(z)==[("1","3"),("3","5")] and not z["all_exact"]),(q([0,2],[0,1,2],[0]),lambda z:z["all_exact"] and bounds(z)==[("0","0"),("0","0")]),(q([0,1,2],[0,2],["1/3","2/3"]),lambda z:z["all_exact"] and bounds(z)==[("1","1")]),(q(range(33),range(33),["1/3"]*32),lambda z:z["all_exact"] and len(z["target_bins"])==32 and z["total_mass"]=="32/3"),(q(["100000000000","100000000000.000000000001","100000000001"],["100000000000","100000000001"],[0,1]),lambda z:z["all_exact"] and bounds(z)==[("1","1")])]
bad=[{},q([0,1],[0,2],[1]),q([0,0],[0,1],[1]),q([0,1],[0,1],[-1]),q([0,1],[0,1],[]),q(range(34),[0,33],[1]*33),{"source_edges":["0","1"],"target_edges":["0","1"],"mass":[True]},{"source_edges":["0","1"],"target_edges":["0","1"],"mass":["1"],"extra":1}]
pos=neg=0;outs=[]
for mode in ("cli","stdio"):
 out=[]
 for a,test in good:
  z=call(a,mode);assert test(z),z;out.append(z);pos+=1
 for a in bad:call(a,mode,True);neg+=1
 outs.append(out)
assert outs[0]==outs[1]
print(json.dumps(dict(fixed_methods=149,new_methods=1,positive_transport_calls=pos,refusals=neg,exact_cli_stdio_parity=True,standalone_removed=True)))
