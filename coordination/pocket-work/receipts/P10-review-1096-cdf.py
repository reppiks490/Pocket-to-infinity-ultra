"""Independent exact abstract CDF reference based on monotone mass coupling."""
import random,json
from fractions import Fraction as F
from cdf_distance import evaluate
rng=random.Random(1096);calls=checks=neg=0
def item(x,a,b):return dict(point=str(x),a=str(a),b=str(b))
for k in range(240):
 n=1+k%64
 xs=[F(10**20 if k%5==0 else -10)+F(i,3) for i in range(n)]
 if k%5==0:xs=[F(10**20+i) for i in range(n)]
 a=[F(rng.randrange(0,8),rng.randrange(1,6)) for _ in xs];b=[F(rng.randrange(0,8),rng.randrange(1,6)) for _ in xs]
 if k%17==0:a=[F(0)]*n
 if k%19==0:b=[F(0)]*n
 items=[item(x,wa,wb) for x,wa,wb in zip(xs,a,b)];rng.shuffle(items)
 z=evaluate(dict(items=items));calls+=1
 ta,tb=sum(a,F(0)),sum(b,F(0))
 assert z["total_a"]==str(ta) and z["total_b"]==str(tb) and z["count"]==n;checks+=3
 if not ta or not tb:
  assert z["status"]=="undefined_zero_total" and z["cdf_area"] is None and z["max_cdf_difference"] is None;checks+=3;continue
 # Compare area against independent monotone coupling, rather than summing CDF gaps.
 la=[[x,w/ta] for x,w in zip(xs,a) if w];lb=[[x,w/tb] for x,w in zip(xs,b) if w]
 i=j=0;area=F(0)
 while i<len(la) and j<len(lb):
  m=min(la[i][1],lb[j][1]);area+=m*abs(la[i][0]-lb[j][0]);la[i][1]-=m;lb[j][1]-=m
  if not la[i][1]:i+=1
  if not lb[j][1]:j+=1
 assert i==len(la) and j==len(lb)
 assert z["cdf_area"]==str(area);checks+=1
 diffs=[]
 for i,x in enumerate(xs):
  ca=sum(a[:i+1],F(0))/ta;cb=sum(b[:i+1],F(0))/tb;d=ca-cb;diffs.append(abs(d))
  r=z["rows"][i]
  assert r["point"]==str(x) and r["a"]==str(a[i]) and r["b"]==str(b[i]) and r["cdf_a"]==str(ca) and r["cdf_b"]==str(cb) and r["difference"]==str(d)
  assert r["next_width"]==(str(xs[i+1]-x) if i+1<n else None) and r["area"]==(str(abs(d)*(xs[i+1]-x)) if i+1<n else None);checks+=8
 assert z["max_cdf_difference"]==str(max(diffs));checks+=1
for rows in [[],[item(0,-1,0)],[item(1,1,1),item("1.0",0,0)],[item("x",1,1)],[item(0,"1/0",1)],[item(i,1,1) for i in range(65)],[item(0,"9"*25,1)]]:
 try:evaluate(dict(items=rows))
 except ValueError:neg+=1
 else:raise AssertionError(rows)
print(json.dumps(dict(positive=calls,field_checks=checks,refusals=neg,scope="abstract supplied nonnegative scalar weights; no population inference")))
