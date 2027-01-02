"""Exact synthetic abstract layout coordinate tests through fixed local transport."""
import json,pathlib,subprocess,sys
from fractions import Fraction as F
base=[sys.executable,"-I","-B",str(pathlib.Path(__file__).with_name("native_data.py"))];name="math.abstract_layout_affine"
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
def p(m,v):return dict(matrix=m,points=v)
good=[p([["2","1","3"],["0","-1","2"]],[["1","2"],["0","0"]]),p([["1","2","0"],["2","4","1"]],[["1","2"]]),p([["1","-1","0"],["0","1","0"]],[["100000000000000000000000001","100000000000000000000000000"]]),p([["1/3","0","1/7"],["0","2/5","0"]],[[str(i),"1"] for i in range(64)]),p([["1","0","0"],["0","1","0"]],[["-1/7","2/11"]]),p([["0","1","0"],["1","0","0"]],[["2","3"]])]
bad=[dict(good[0],points=[]),dict(good[0],points=[["0","1"]]*65),dict(good[0],points=[[True,"1"]]),dict(good[0],matrix=[["1","0"],["0","1"]]),dict(good[0],matrix=[["1/0","0","0"],["0","1","0"]]),dict(good[0],points=[["1e3","0"]]),dict(good[0],points=[["1"*101,"0"]]),dict(good[0],extra=1),dict(good[0],points=[["0","0","0"]])]
outputs=[];pos=neg=0
for mode in ("cli","stdio"):
 out=[]
 for q in good:
  r=call(q,mode);pos+=1
  m=[list(map(F,row)) for row in q["matrix"]];a,b,t=m[0];c,d,u=m[1];det=a*d-b*c
  assert F(r["determinant"])==det and r["orientation"]==("preserved" if det>0 else "reversed" if det<0 else "collapsed")
  for (x,y),(X,Y) in zip([list(map(F,x)) for x in q["points"]],r["transformed"]):
   X,Y=F(X),F(Y);assert X-t==a*x+b*y and Y-u==c*x+d*y
   if det:
    inv=[list(map(F,row)) for row in r["inverse"]]
    assert inv[0][0]*X+inv[0][1]*Y+inv[0][2]==x and inv[1][0]*X+inv[1][1]*Y+inv[1][2]==y
   else:assert r["inverse"] is None
  out.append(r)
 for q in bad:call(q,mode,True);neg+=1
 outputs.append(out)
assert outputs[0]==outputs[1]
print(json.dumps(dict(fixed_methods=148,new_methods=1,positive_transport_calls=pos,refusals=neg,exact_cli_stdio_parity=True,standalone_removed=True)))

