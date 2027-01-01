"""Exact capacity-constrained allocation of ordinary indivisible inventory or work units."""
from fractions import Fraction as F
import re,json,sys
ID=re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,63}\Z')
def need(ok,msg):
 if not ok:raise ValueError(msg)
def integer(x,lo,hi):return type(x) is int and lo<=x<=hi
def allocate(a):
 need(type(a) is dict and set(a)=={'total','rows'},'schema')
 total,rows=a['total'],a['rows']
 need(integer(total,0,10**12) and type(rows) is list and len(rows)<=500,'bounds')
 seen=set()
 for x in rows:
  need(type(x) is dict and set(x)=={'id','weight','minimum','maximum'},'row schema')
  k=x['id'];need(type(k) is str and ID.fullmatch(k) and k not in seen,'identity');seen.add(k)
  need(integer(x['weight'],1,10**9) and integer(x['minimum'],0,10**12) and integer(x['maximum'],x['minimum'],10**12),'row limits')
 rows=sorted(rows,key=lambda x:x['id'])
 minimum=sum(x['minimum'] for x in rows);maximum=sum(x['maximum'] for x in rows)
 need(minimum<=total<=maximum,'infeasible total')
 remaining=total-minimum
 caps=[x['maximum']-x['minimum'] for x in rows];weights=[x['weight'] for x in rows]
 extra=[F(0) for x in rows];active={i for i,c in enumerate(caps) if c}
 saturated=[]
 while active and remaining:
  denom=sum(weights[i] for i in active)
  clips=sorted(i for i in active if F(remaining*weights[i],denom)>=caps[i])
  if not clips:
   for i in active:extra[i]=F(remaining*weights[i],denom)
   remaining=0
  else:
   for i in clips:extra[i]=F(caps[i]);remaining-=caps[i];active.remove(i);saturated.append(rows[i]['id'])
 assert remaining==0
 ideals=[F(x['minimum'])+e for x,e in zip(rows,extra)]
 floors=[q.numerator//q.denominator for q in ideals]
 remainder=total-sum(floors)
 order=sorted((i for i,q in enumerate(ideals) if q>floors[i]),key=lambda i:(-(ideals[i]-floors[i]),rows[i]['id']))
 assert 0<=remainder<=len(order)
 winners=set(order[:remainder]);out=[]
 for i,x in enumerate(rows):
  y=floors[i]+(i in winners);assert x['minimum']<=y<=x['maximum']
  out.append(dict(**x,ideal_exact=str(ideals[i]),allocated=y,remainder_award=i in winners))
 assert sum(x['allocated'] for x in out)==total
 return dict(total=total,allocated_total=total,minimum_total=minimum,maximum_total=maximum,policy='reserve minima; redistribute weighted residual at caps; largest remainder, ASCII id tie',saturated=saturated,remainder_awards=[rows[i]['id'] for i in order[:remainder]],rows=out)
def unique(pairs):
 out={}
 for k,v in pairs:
  need(k not in out,'duplicate key');out[k]=v
 return out
if __name__=='__main__':
 try:
  s=sys.stdin.read(500001);need(len(s)<=500000,'input bound')
  print(json.dumps(allocate(json.loads(s,object_pairs_hook=unique)),indent=2,sort_keys=True))
 except (ValueError,TypeError,RecursionError) as exc:print(str(exc),file=sys.stderr);raise SystemExit(2)
