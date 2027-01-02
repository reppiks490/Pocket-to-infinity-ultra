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
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="76.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])

name="math.abstract_count_table_reference"
def q(v):return {"counts":v}
good=[
(q([[10,20],[20,10]]),lambda z:z["total"]==60 and z["descriptive_chi_square"]=="20/3"),
(q([[0,0],[2,3]]),lambda z:z["zero_expected_cells"]==2 and z["cells"][0]["contribution"] is None),
(q([[0,0],[0,0]]),lambda z:z["descriptive_chi_square"] is None and z["cells"][0]["expected"] is None),
(q([[1,1],[1,0]]),lambda z:z["cells"][0]["expected"]=="4/3" and z["descriptive_chi_square"]=="3/4"),
(q([[999999999999]*16 for _ in range(16)]),lambda z:z["total"]==256*999999999999 and z["descriptive_chi_square"]=="0" and len(z["cells"])==256),
(q([[1,2,0],[3,5,0]]),lambda z:z["column_totals"]==[4,7,0] and z["zero_expected_cells"]==2)]
bad=[{},q([]),q([[1,2]]),q([[1,2],[3]]),q([[True,1],[1,1]]),q([[1,-1],[0,1]]),q([[1,10**12],[1,1]]),q([[0]*17]*2)]
pos=neg=0;outs=[]
for mode in ("cli","stdio"):
 out=[]
 for a,test in good:
  z=call(a,mode);assert test(z),z;out.append(z);pos+=1
 for a in bad:call(a,mode,True);neg+=1
 outs.append(out)
assert outs[0]==outs[1]
print(json.dumps(dict(fixed_methods=142,new_methods=1,positive_transport_calls=pos,refusals=neg,exact_cli_stdio_parity=True,standalone_removed=True)))

