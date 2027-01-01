"""Independent v36 abstract rectangle union invariant benchmark: no physical or external claims."""
import sys,pathlib,subprocess,json,random
from fractions import Fraction as F
from collections import Counter
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())];name="math.abstract_rectangle_union"
def call(a,mode,bad=False):
 if mode=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a),text=True,capture_output=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert r.returncode==0,r.stderr;return json.loads(r.stdout)
 q=[dict(jsonrpc="2.0",id=1,method="initialize",params={"protocolVersion":"2025-11-25"}),dict(jsonrpc="2.0",id=2,method="tools/call",params={"name":name,"arguments":a})]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),text=True,capture_output=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="36.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
rng=random.Random(36123);cases=[]
for j in range(12):
 rect=[]
 for i in range(32):
  x,y=rng.randrange(-20,20),rng.randrange(-20,20);X,Y=x+rng.randrange(1,13),y+rng.randrange(1,13);rect.append((x,y,X,Y))
 cases.append(rect)
def make(rect,j,reverse=False):
 off=10**18 if j%2 else 0;den=3+j
 rows=[dict(id=f"r{i}",x0=str(F(x,den)+off),y0=str(F(y,den)),x1=str(F(X,den)+off),y1=str(F(Y,den))) for i,(x,y,X,Y) in enumerate(rect)]
 return {"rectangles":rows[::-1] if reverse else rows}
pos=neg=fields=cells=0
for j,rect in enumerate(cases):
 xmin=min(r[0] for r in rect);xmax=max(r[2] for r in rect);ymin=min(r[1] for r in rect);ymax=max(r[3] for r in rect)
 counts=Counter()
 # Integer unit raster, independent from candidate edge partition.
 for x in range(xmin,xmax):
  for y in range(ymin,ymax):counts[sum(a<=x<c and b<=y<d for a,b,c,d in rect)]+=1
 cells+=(xmax-xmin)*(ymax-ymin);den=(3+j)**2
 exp={i:F(counts[i],den) for i in range(33)}
 for mode in ("cli","stdio"):
  r=call(make(rect,j,mode=="stdio"),mode);pos+=1
  depths={z["depth"]:F(z["area"]) for z in r["depth_areas"]}
  assert depths==exp
  assert F(r["union_area"])==sum(exp[i] for i in range(1,33)) and F(r["overlap_area"])==sum(exp[i] for i in range(2,33))
  assert F(r["sum_area"])==sum(i*exp[i] for i in exp) and F(r["uncovered_box_area"])==exp[0] and F(r["bounding_box"]["area"])==sum(exp.values())
  assert r["max_depth"]==max(i for i,v in exp.items() if v)
  rows=r["rectangles"];assert len(rows)==32
  for i,z in enumerate(rows):
   k=31-i if mode=="stdio" else i;a,b,c,d=rect[k];assert z["id"]==f"r{k}" and F(z["area"])==F((c-a)*(d-b),den)
  fields+=33+6+64
for mode in ("cli","stdio"):
 a=make(cases[0],0);bad=[dict(rectangles=[]),dict(rectangles=a["rectangles"]+[a["rectangles"][0]]),dict(rectangles=[dict(a["rectangles"][0],x0="1/0")]),dict(rectangles=[dict(a["rectangles"][0],id="")])]
 for x in bad:call(x,mode,True);neg+=1
print(json.dumps(dict(workloads=12,rectangles=384,independent_raster_cells=cells,field_assertions=fields,positive=pos,refusals=neg,local_only=True,external_host=False)))
