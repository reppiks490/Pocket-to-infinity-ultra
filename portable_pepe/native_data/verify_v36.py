"""Exact abstract layout coverage controls and bounded typed input."""
import csv,io,hashlib,json,pathlib,subprocess,sys
from fractions import Fraction as F
base=[sys.executable,"-I","-B",str(pathlib.Path(__file__).with_name("native_data.py"))];name="math.abstract_rectangle_union"
def call(a,m,bad=False):
 if m=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a).replace("Infinity","1e999"),capture_output=True,text=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert r.returncode==0,r.stderr;return json.loads(r.stdout)
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":a}}]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x).replace("Infinity","1e999")+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="56.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
def rect(i,x,y,X,Y):return dict(id=i,x0=str(x),y0=str(y),x1=str(X),y1=str(Y))
def p(*r):return dict(rectangles=list(r))
good=[p(rect("a",0,0,2,2),rect("b",1,1,3,3)),p(rect("a",0,0,1,1),rect("b",1,0,2,1)),p(*(rect("x"+str(i),0,0,"1/3","2/3") for i in range(32))),p(rect("a",10**18,0,10**18+1,1)),p(rect("a","-1/2",0,0,1),rect("b",1,0,"3/2",1))]
expected=[("7","1","8","9","2",2,False),("2","0","2","2","0",1,False),("2/9","2/9","64/9","2/9","0",32,False),("1","0","1","1","0",1,True),("1","0","1","2","1",1,False)]
bad=[p(),p(*(rect("x"+str(i),0,0,1,1) for i in range(33))),p(rect("a",0,0,1,1),rect("a",0,0,1,1)),p(rect("a","nan",0,1,1)),p(rect("a",0,0,0,1)),p(rect("a",1,0,0,1)),dict(rectangles=[dict(rect("a",0,0,1,1),x0=[0])])]
outputs=[];pos=neg=0
for m in ("cli","stdio"):
 out=[]
 for a,w in zip(good,expected):
  r=call(a,m);pos+=1
  assert (r["union_area"],r["overlap_area"],r["sum_area"],r["bounding_box"]["area"],r["uncovered_box_area"],r["max_depth"],r["float_endpoint_collision"])==w
  assert sum(F(x["area"]) for x in r["depth_areas"])==F(w[3])
  assert sum(x["depth"]*F(x["area"]) for x in r["depth_areas"])==F(w[2])
  out.append(r)
 for a in bad:call(a,m,True);neg+=1
 outputs.append(out)
assert outputs[0]==outputs[1]
print(json.dumps(dict(fixed_methods=101,new_methods=1,positive_transport_calls=pos,refusals=neg,exact_cli_stdio_parity=True,max_rectangles=32)))
