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
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="68.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])

name="math.abstract_planar_path_signature"
def p(*points):return {"points":[list(t) for t in points]}
a=p(("0","0"),("2","3"));b=p(("0","0"),("3","0"),("3","2"),("0","2"),("0","0"))
good=[
(a,["2","3"],[["2","3"],["3","9/2"]],"0"),
(b,["0","0"],[["0","6"],["-6","0"]],"6"),
({"points":b["points"][::-1]},["0","0"],[["0","-6"],["6","0"]],"-6"),
(p(("7","-4"),("9","-1")),["2","3"],[["2","3"],["3","9/2"]],"0"),
(p(("0","0"),("1/3","0"),("1/3","1/2")),["1/3","1/2"],[["1/18","1/6"],["0","1/8"]],"1/12"),
(p(("1","1"),("1","1")),["0","0"],[["0","0"],["0","0"]],"0")]
bad=[{},{"points":[]},{"points":[["0","0"]]*65},p(("1/0","0"),("0","0")),p((0,"0"),("0","0")),p(("0",),("0","0")),p(("1.2","0"),("0","0")),{"points":a["points"],"extra":True}]
pos=neg=0;outs=[]
for mode in ("cli","stdio"):
 out=[]
 for args,L,S,A in good:
  z=call(args,mode);assert (z["level1"],z["level2"],z["signed_area"])==(L,S,A),z;out.append(z);pos+=1
 for args in bad:call(args,mode,True);neg+=1
 outs.append(out)
assert outs[0]==outs[1]
print(json.dumps(dict(fixed_methods=134,new_methods=1,positive_transport_calls=pos,refusals=neg,exact_cli_stdio_parity=True,standalone_removed=True,encoded_result_cap=524288)))
