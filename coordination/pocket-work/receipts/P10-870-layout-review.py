"""Independent exact abstract rectangle layout cell oracle."""
import json,subprocess,sys,pathlib,random,hashlib
from fractions import Fraction as F
r=pathlib.Path(sys.argv[1]).resolve()
for line in (r/"README.md").read_text().splitlines():
 if "  " in line and len(line.split("  ",1)[0])==64:
  h,n=line.split("  ",1);assert hashlib.sha256((r/n).read_bytes()).hexdigest()==h
base=[sys.executable,"-I","-B",str(r/"rectangle_coverage.py")]
x=subprocess.run(base,input=(r/"example.json").read_text(),capture_output=True,text=True,check=True)
assert json.loads(x.stdout)==json.loads((r/"example.expected.json").read_text())
rng=random.Random(870);fields=0;cases=0;cells=0
for n in [1,2,3,4,8,12,16,32]:
 for trial in range(8):
  scale=[1,2,3,5][trial%4];off=10**18 if trial>=6 else 0
  rect=[]
  for i in range(n):
   x,y=[rng.randrange(-8,8) for _ in range(2)];X=x+rng.randrange(1,7);Y=y+rng.randrange(1,7)
   rect.append((x,y,X,Y))
  d=dict(rectangles=[dict(id=f"r{i}",x0=str(F(x,scale)+off),y0=str(F(y,scale)+off),x1=str(F(X,scale)+off),y1=str(F(Y,scale)+off)) for i,(x,y,X,Y) in enumerate(rect)])
  z=json.loads(subprocess.run(base,input=json.dumps(d),capture_output=True,text=True,check=True,timeout=20).stdout);cases+=1
  x0=min(x for x,y,X,Y in rect);y0=min(y for x,y,X,Y in rect);x1=max(X for x,y,X,Y in rect);y1=max(Y for x,y,X,Y in rect)
  counts=[0]*(n+1)
  for x in range(x0,x1):
   for y in range(y0,y1):
    k=sum(a<=x<c and b<=y<e for a,b,c,e in rect);counts[k]+=1;cells+=1
  area=lambda v:str(F(v,scale*scale))
  assert z["depth_areas"]==[dict(depth=i,area=area(c)) for i,c in enumerate(counts)];fields+=2*len(counts)
  assert z["union_area"]==area(sum(counts[1:])) and z["overlap_area"]==area(sum(counts[2:])) and z["sum_area"]==area(sum(i*c for i,c in enumerate(counts))) and z["uncovered_box_area"]==area(counts[0]) and z["max_depth"]==max(i for i,c in enumerate(counts) if c);fields+=5
  assert z["bounding_box"]==dict(x0=str(F(x0,scale)+off),y0=str(F(y0,scale)+off),x1=str(F(x1,scale)+off),y1=str(F(y1,scale)+off),area=area((x1-x0)*(y1-y0)));fields+=5
  for i,(x,y,X,Y) in enumerate(rect):
   assert z["rectangles"][i]==dict(id=f"r{i}",x0=str(F(x,scale)+off),y0=str(F(y,scale)+off),x1=str(F(X,scale)+off),y1=str(F(Y,scale)+off),area=area((X-x)*(Y-y)));fields+=6
good=dict(id="r0",x0="0",y0="0",x1="1",y1="1")
bad=[[],[dict(good,x1="0")],[dict(good,x0="1/0")],[good,good],[dict(good,id="bad/id")],[dict(good,x0=True)],[dict(good,id=f"r{i}") for i in range(33)]]
for a in bad:
 x=subprocess.run(base,input=json.dumps(dict(rectangles=a)),capture_output=True,text=True);assert x.returncode==2 and not x.stdout
print(json.dumps(dict(workloads=cases,cells=cells,exact_fields=fields,refusals=len(bad),sample_exact=True,source_hashes=4)))
