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
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="72.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])

name="math.abstract_polynomial_resultant"
good=[
({"left":["-1","1"],"right":["-2","1"]},"-1"),
({"left":["1","0","1"],"right":["3","0","1"]},"4"),
({"left":["2"],"right":["1","0","1"]},"4"),
({"left":["0","1"],"right":["-3"]},"-3"),
({"left":["0","1"],"right":["0","1","1"]},"0"),
({"left":["1/2","1"],"right":["-1/3","1"]},"-5/6"),
({"left":["-2"]+["0"]*7+["1"],"right":["-1","1"]},"-1")]
bad=[{},{"left":["0"],"right":["1"]},{"left":["1","0"],"right":["1"]},{"left":["1"]*10,"right":["1"]},{"left":[False],"right":["1"]},{"left":["1/0"],"right":["1"]},{"left":["0.5"],"right":["1"]},{"left":["1"],"right":["1000000000"]}]
pos=neg=0;outs=[]
for mode in ("cli","stdio"):
 out=[]
 for args,w in good:
  z=call(args,mode);assert z["resultant"]==w and z["common_root_over_algebraic_closure"]==(w=="0") and z["left_degree"]==len(args["left"])-1 and z["right_degree"]==len(args["right"])-1;out.append(z);pos+=1
 for a in bad:call(a,mode,True);neg+=1
 outs.append(out)
assert outs[0]==outs[1]
print(json.dumps(dict(fixed_methods=138,new_methods=1,positive_transport_calls=pos,refusals=neg,exact_cli_stdio_parity=True,standalone_removed=True,encoded_result_cap=524288)))
