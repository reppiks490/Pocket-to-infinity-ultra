"""Independent finite and recurring numeral reconstruction and rounding oracle."""
import json,hashlib,random
from fractions import Fraction as F
from pathlib import Path
PINS={'radix_round.py':'48b1692703e3bf4f4687470e86fb343a20db288d71a2f10545a0f2c7bd2be480','radix_expand.py':'884181916e8a1ddaba4f89bb6da6ac1b638c82c8d635c166a12e5628c308e85b','radix_sparse.py':'a75e6abc55f5ac6e0c3d4f572d12e69b92353aa73aa5ac28e0a81ffe3a56c2ec'}
def digits(s,b):return int(s,b)if s else 0
def fixed(text,b):
 sign=-1 if text.startswith('-')else 1;s=text.lstrip('-');a,_,c=s.partition('.');return sign*(F(digits(a,b))+F(digits(c,b),b**len(c)))
def main():
 for p,h in PINS.items():assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h
 from radix_expand import expand
 from radix_round import round_value
 from radix_sparse import audit
 rng=random.Random(5701);counts=dict(terminating=0,repeating=0,truncated=0);rounds=ties=0
 for b in range(2,37):
  for i in range(8):
   v=F(rng.randint(-500000,500000),rng.randint(1,140))if i<5 else F((-1)**i,2*b**(i%4))
   lim=[1,5,12,32,128][i%5];a=expand(dict(value=str(v),base=b,max_digits=lim));counts[a['status']]+=1;sgn=-1 if v<0 else 1;s=a['digits'];t=sgn*(F(digits(a['integer'],b))+F(digits(s,b),b**len(s)))
   assert t==F(a['truncated_value']) and v-t==F(a['error'])
   if a['status']=='terminating':assert v==t and a['repeat']is None
   elif a['status']=='repeating':
    pre=a['nonrepeating'];rep=a['repeat'];assert rep and len(pre+rep)==len(s)
    exact=sgn*(F(digits(a['integer'],b))+F(digits(pre,b),b**len(pre))+F(digits(rep,b),b**len(pre)*(b**len(rep)-1)));assert exact==v
    for k in range(1,len(rep)):assert rep!=rep[:k]*(len(rep)//k) or len(rep)%k!=0
   else:assert len(s)==lim and a['repeat']is None and 0<abs(v-t)<F(1,b**lim)
   for mode in ('half_even','half_away'):
    p=i%5;z=v*b**p;lo=z//1;hi=-(-z//1);options=[lo,hi];dist=[abs(z-x)for x in options]
    if dist[0]==dist[1] and lo!=hi:
     target=lo if (mode=='half_even' and lo%2==0)or(mode=='half_away'and z<0)else hi;ties+=1
    else:target=options[dist.index(min(dist))]
    o=round_value(dict(value=str(v),base=b,places=p,mode=mode));assert int(o['scaled_integer'])==target and fixed(o['text'],b)==F(target,b**p) and F(o['error'])==F(target,b**p)-v;rounds+=1
 for b in range(2,37):
  for p in (0,1,4):
   for k in (0,1,2,7):
    for sign in (-1,1):
     v=F(sign*(2*k+1),2*b**p)
     for mode in ('half_even','half_away'):
      expected=sign*(k+(k%2 if mode=='half_even' else 1));o=round_value(dict(value=str(v),base=b,places=p,mode=mode));assert o['tie'] and int(o['scaled_integer'])==expected and fixed(o['text'],b)==F(expected,b**p);rounds+=1;ties+=1
 # A period longer than the given 128-digit bound, no invented cycle.
 a=expand(dict(value='1/131',base=10,max_digits=128));assert a['status']=='truncated' and len(a['digits'])==128
 for mask in range(64):
  vals=['1/6','0','-1/7','1/2','-0','1/3'];rows=[{'id':str(i),**({'value':v}if mask>>i&1 else {})}for i,v in enumerate(vals)];a=audit(dict(rows=rows,base=10,max_digits=5,places=2,mode='half_even'));assert a['observed']==mask.bit_count();assert a['coverage']==str(F(mask.bit_count(),6));assert all((r['rounding']is not None)==bool(mask>>i&1)for i,r in enumerate(a['rows']))
 print(json.dumps(dict(bases=35,expansions=sum(counts.values()),expansion_status=counts,rounding_checks=rounds,exact_ties=ties,sparse_masks=64,max_prefix_digits=128,mismatches=0,scope='Actual isolated ordinary numeric representation only'),sort_keys=True,indent=2))
if __name__=='__main__':main()
