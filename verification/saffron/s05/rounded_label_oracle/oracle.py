"""Independent Decimal quantization and interval witness controls."""
from fractions import Fraction as F
from decimal import Decimal as D,localcontext,ROUND_HALF_EVEN,ROUND_HALF_UP
from pathlib import Path
import random,hashlib,json
from preimage import interval
from compatibility import evaluate
from sparse_labels import evaluate as sparse
def rounded(x,p,mode):
 with localcontext() as c:
  c.prec=200
  y=(D(x.numerator)/D(x.denominator)).quantize(D(10)**-p,rounding=ROUND_HALF_EVEN if mode=='half_even' else ROUND_HALF_UP)
  if y==0:y=abs(y)
  return format(y,f'.{p}f')
def contains(row,x):
 l,h=F(row['lower']),F(row['upper'])
 return (x>l or x==l and row['lower_closed']) and (x<h or x==h and row['upper_closed'])
def witness(reports):
 # For continuous rational intervals, all changes occur at half-quantum endpoints.
 bounds=sorted({F(r['display'])+sgn*F(1,2*10**r['places']) for r in reports for sgn in (-1,1)})
 mids=[(a+b)/2 for a,b in zip(bounds,bounds[1:])]
 fn=lambda x:all(rounded(x,r['places'],r['mode'])==r['display'] for r in reports)
 inside=[x for x in bounds if fn(x)]
 return 'interval' if any(fn(x) for x in mids) else 'point' if inside else 'empty'
def run():
 probes=0;labels=0;ties=0;naive=0
 for p in (0,1,2,7,16,32):
  q=10**p;eps=F(1,100*q)
  for n in range(-20,21):
   for mode in ('half_even','half_up'):
    d=rounded(F(n,q),p,mode);r=interval(d,p,mode);labels+=1
    a,b=F(r['lower']),F(r['upper'])
    for x in (a-eps,a,a+eps,F(n,q),b-eps,b,b+eps):
     got=rounded(x,p,mode)==d;assert contains(r,x)==got;probes+=1
    ties+=2
 for i in range(60):
  a=F(10**30)+F(i,10**32);b=a+F(1,10**32)
  assert float(a)==float(b) and a!=b;naive+=1
 rng=random.Random(64);counts={'interval':0,'point':0,'empty':0}
 for i in range(180):
  if i%6==0:
   reports=[dict(id='a',display='0',places=0,mode='half_even'),dict(id='b',display='1',places=0,mode='half_up')]
  elif i%6==1:
   reports=[dict(id='a',display='0',places=0,mode='half_up'),dict(id='b',display='1',places=0,mode='half_up')]
  else:
   x=F(rng.randint(-500,500),100);reports=[]
   for j in range(rng.randint(1,5)):
    p=rng.randrange(4);mode=('half_even','half_up')[j%2];z=x+(F(1) if i%6==2 and j==0 else 0)
    reports.append(dict(id=str(j),display=rounded(z,p,mode),places=p,mode=mode))
  ref=witness(reports);r=evaluate({'reports':reports})['intersection'];assert r['status']==ref;counts[ref]+=1
 masks=0
 options=[('0',0,'half_even'),('1',0,'half_up'),('0.5',1,'half_even'),('0.50',2,'half_up'),('2',0,'half_even'),('0.5',1,'half_up')]
 for mask in range(64):
  items=[];active=[]
  for i,(d,p,m) in enumerate(options):
   lbl=dict(display=d,places=p,mode=m);item={'id':str(i)}
   if mask&(1<<i):item['label']=lbl;active.append(dict(id=str(i),**lbl))
   items.append(item)
  r=sparse({'items':items});status=witness(active) if active else 'unknown'
  assert r['observed_intersection']['status']==status
  assert r['complete_status']==(status if mask==63 or status=='empty' else 'unknown')
  masks+=1
 return {'source_sha256':{f:hashlib.sha256(Path(f).read_bytes()).hexdigest() for f in ('preimage.py','compatibility.py','sparse_labels.py')},'labels':labels,'decimal_membership_probes':probes,'tie_probes':ties,'intersection_cases':180,'intersection_status_counts':counts,'sparse_masks':masks,'naive_float_endpoint_collapses':naive,'mismatches':0,'scope':'Mathematical label-compatible rational sets only; no true original or probability/measurement inference.'}
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
