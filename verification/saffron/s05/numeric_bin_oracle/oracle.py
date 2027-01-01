import random,json,hashlib
from pathlib import Path
from fractions import Fraction as F
from edges import evaluate as make
from binning import evaluate as assign
from sparse_bins import evaluate as batch
def linear(e,x):
 for i,(a,b) in enumerate(zip(e,e[1:])):
  if a<=x<b or (i==len(e)-2 and x==b):return i
 return "below" if x<e[0] else "above"
def run():
 rng=random.Random(61);ncheck=0;weighted=0;collisions=0;float_fail=0
 for i in range(120):
  a=F(10**25 if i<60 else 0)+F(rng.randint(-20,20),7);n=rng.randint(1,16);width=F(rng.randint(1,10),rng.randint(11,500));b=a+n*width
  g={"lower":str(a),"upper":str(b),"bins":n,"places":1}
  q=make(g);e=[a+j*width for j in range(n+1)];assert q["edges"]==list(map(str,e))
  collisions+=len(q["display_collisions"])
  vals=[a-width,*e,*[(l+h)/2 for l,h in zip(e,e[1:])],b+width];ref=[linear(e,v) for v in vals]
  z=assign({"edges":q["edges"],"values":list(map(str,vals))});assert z["assignments"]==ref;ncheck+=len(vals)
  if len(set(map(float,e)))<len(e):float_fail+=1
  items=[];pairs={}
  for j,v in enumerate(vals):
   w=F(j%5,3);row={"id":str(j),"value":str(v)}
   if j%4:row["weight"]=str(w);pairs[j]=w
   items.append(row)
  r=batch({"grid":{"mode":"uniform",**g},"items":items});total=sum((w for j,w in pairs.items() if type(ref[j]) is int),F(0))
  assert r["paired_observed"]==len(pairs)
  for k,c in enumerate(r["bins"]):
   selected=[w for j,w in pairs.items() if ref[j]==k];assert c["count"]==ref.count(k) and c["paired_count"]==len(selected)
   assert c["weight"]==(str(sum(selected,F(0))) if selected else None)
   assert c["weight_share"]==(str(sum(selected,F(0))/total) if selected and total else None)
   weighted+=1
  assert r["in_range_weight"]==(str(total) if r["in_range_paired"] else None)
  assert r["paired_weight"]==str(sum(pairs.values(),F(0)))
 for mask in range(64):
  rows=[{"id":str(i),"value":str(i%2),**({"weight":"0" if i%2 else "1"} if mask>>i&1 else {})} for i in range(6)]
  r=batch({"grid":{"mode":"explicit","edges":["0","1","2"]},"items":rows})
  assert r["values_observed"]==6 and r["paired_observed"]==mask.bit_count()
  assert r["bins"][0]["paired_count"]==sum(bool(mask>>i&1) for i in (0,2,4))
 assert float_fail>=60 and collisions>0
 # A naive right-closed bin assigns an internal edge left; exact convention assigns it right.
 assert assign({"edges":["0","1","2"],"values":["1"]})["assignments"]==[1]
 return {"grids":120,"membership_checks":ncheck,"weighted_bin_checks":weighted,"adjacent_display_collisions":collisions,"float_edge_collapse_cases":float_fail,"sparse_masks":64,"right_closed_mutant_disconfirmed":True,"mismatches":0,"source_sha256":{p:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in ("edges.py","binning.py","sparse_bins.py")}}
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,indent=2))
