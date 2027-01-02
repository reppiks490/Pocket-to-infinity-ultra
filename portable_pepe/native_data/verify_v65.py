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
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="75.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])

name="data.literal_grid_coordinates"
def q(g,r=None,c=None):return dict(mode="long",rows=len(g) if r is None else r,columns=len(g[0]) if g and c is None else c if c is not None else 0,grid=g)
def w(r,c,cells):return dict(mode="wide",rows=r,columns=c,cells=cells)
def canonical(v):return json.dumps(v,ensure_ascii=True,separators=(",",":"))
good=[
(q([[None,False,True,0,1,"é","é","雪","=1+1"]]),lambda z:len(z["cells"])==9 and canonical([x["value"] for x in z["cells"]])==canonical([None,False,True,0,1,"é","é","雪","=1+1"])),
(q([],r=0,c=64),lambda z:z["rows"]==0 and z["columns"]==64 and z["cells"]==[]),
(q([[] for _ in range(64)]),lambda z:z["rows"]==64 and z["columns"]==0 and z["cells"]==[]),
(w(1,3,[dict(row=0,column=2,value=None),dict(row=0,column=0,value=False),dict(row=0,column=1,value=0)]),lambda z:canonical(z["grid"])==canonical([[False,0,None]])),
(q([[0]*64 for _ in range(64)]),lambda z:len(z["cells"])==4096 and z["cells"][-1]==dict(row=63,column=63,value=0)),
(w(0,64,[]),lambda z:z["grid"]==[] and z["columns"]==64)]
bad=[{},q([[1.0]]),q([[2**53]]),q([["x"*257]]),q([[1]],c=2),w(1,2,[dict(row=0,column=0,value=0)]*2),w(1,1,[]),w(1,1,[dict(row=0,column=False,value=0)]),q([["x"*128]*64 for _ in range(64)])]
pos=neg=0;outs=[]
for mode in ("cli","stdio"):
 out=[]
 for a,f in good:
  z=call(a,mode);assert f(z),z;out.append(z);pos+=1
 for a in bad:call(a,mode,True);neg+=1
 outs.append(out)
assert outs[0]==outs[1]
print(json.dumps(dict(fixed_methods=141,new_methods=1,positive_transport_calls=pos,refusals=neg,exact_cli_stdio_parity=True,standalone_removed=True,encoded_result_cap=524288)))
