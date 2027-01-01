"""Independent pair-order, exact-root display and sparse coverage controls."""
import json,hashlib,random,itertools
from pathlib import Path
from fractions import Fraction as F
from decimal import Decimal as D,ROUND_HALF_EVEN,ROUND_HALF_UP,localcontext
PINS={'rank_compare.py':'f495363473b360717db55c954272e1283f92715b3eb97d62cf8406f14f081c62','rank_round.py':'46d0d4efe7fe2270368598c9a1158568c9a0b033c4a4bff5feb951f8fb0e207f','rank_sparse.py':'9573fa5ed94ad245d4d12195cfeb10b24342a2910341712823a3c0bc37afec65'}
K=['concordant','discordant','left_tie','right_tie','both_tie']
def independent(v):
 q=dict.fromkeys(K,0)
 for (a,b),(c,d)in itertools.combinations(v,2):
  dx=a-c;dy=b-d
  if dx*dy>0:k=0
  elif dx*dy<0:k=1
  elif dx==dy==0:k=4
  elif dx==0:k=2
  else:k=3
  q[K[k]]+=1
 return q
def main():
 for p,h in PINS.items():assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h
 from rank_compare import compare
 from rank_round import display,root_units
 from rank_sparse import audit
 rng=random.Random(5601);pairs=0;float_errors=0;root_checks=0;variants=0
 for i in range(120):
  n=2+i%11;v=[(F(rng.randrange(-4,5),3),F(rng.randrange(-4,5),5))for _ in range(n)]
  if i%2==0:v=[(F(10**18+j),F(j))for j in range(n)]
  rows=[dict(id=str(j),left=str(a),right=str(b))for j,(a,b)in enumerate(v)];r=compare({'items':rows});q=independent(v);assert r['counts']==q;assert compare({'items':rows[::-1]})['counts']==q;pairs+=n*(n-1)//2;float_errors+=r['float_pair_disagreements']
  c,d,l,h,b=(q[k]for k in K);s=c-d;den=(c+d+l)*(c+d+h);assert r['tau_b_squared']==(str(F(s*s,den))if den else None);assert r['tau_a']==str(F(s,n*(n-1)//2))
  for mode,dm in [('half_even',ROUND_HALF_EVEN),('half_away',ROUND_HALF_UP)]:
   p=i%7;out=display({'items':rows,'places':p,'mode':mode})
   if den:
    with localcontext() as ctx:
     ctx.prec=90;root=D(s)/D(den).sqrt();expected=int((root*10**p).to_integral_value(rounding=dm))
    assert out['tau_b_units']==expected;root_checks+=1
   else:assert out['tau_b_units']is None
   target=100*10**p;v2=[F(q[k]*target,r['pairs'])for k in K];opts=[tuple(set((x//1,-((-x)//1))))for x in v2];possible=[z for z in itertools.product(*opts)if sum(z)==target];best=min(possible,key=lambda z:(sum(abs(x-y)for x,y in zip(v2,z)),tuple(-x for x in z)));assert tuple(out['percent_units'][k]for k in K)==best;variants+=len(possible)
 tie_checks=0
 for p in range(7):
  for n in (0,1,2,3,7):
   root=F(2*n+1,2*10**p)
   if root>1:continue
   for sign in (-1,1):
    assert root_units(root*root,sign,p,'half_even')==sign*(n+n%2);assert root_units(root*root,sign,p,'half_away')==sign*(n+1);tie_checks+=2
 masks=0
 v=[(F(0),F(1)),(F(1),F(0)),(F(1),F(1))]
 for mask in range(64):
  rows=[{'id':str(i),**({'left':str(a)}if mask>>i&1 else {}),**({'right':str(b)}if mask>>(i+3)&1 else {})}for i,(a,b)in enumerate(v)];r=audit({'items':rows});known=[v[i]for i in range(3)if mask>>i&1 and mask>>(i+3)&1];p=len(known)*(len(known)-1)//2;assert r['known_pairs']==p and r['pair_coverage']==str(F(p,3));assert (r['known']['counts']if r['known']else None)==(independent(known)if p else None);assert (r['full']is not None)==(mask==63);masks+=1
 print(json.dumps(dict(cases=120,pairs=pairs,float_pair_disagreements=float_errors,decimal_root_checks=root_checks,exact_midpoint_controls=tie_checks,feasible_display_variants=variants,sparse_masks=masks,mismatches=0,scope='Actual isolated exact nonpersonal abstract order only'),sort_keys=True,indent=2))
if __name__=='__main__':main()
