"""Exact residual audit of rounded ordinary equality solution display."""
import hashlib,json,sys
from pathlib import Path
from fractions import Fraction as F
from linear_system import solve,num,need,unique
from interval_round import closest,fmt
PINS={'linear_system.py':'be85cd349a0cadad6368a4c11a7d2692b7efceab3730e63847cd3cdf50ec77a5','interval_round.py':'42507c920ce5e1802a915357a3dec47524159f6d99830f4d995af3603b38befd'}
def display(d):
 for p,h in PINS.items():need(hashlib.sha256(Path(__file__).with_name(p).read_bytes()).hexdigest()==h,'dependency mismatch')
 need(type(d) is dict and set(d)=={'system','digits','mode','tolerance'},'schema')
 k,m,t=d['digits'],d['mode'],num(d['tolerance']);need(type(k)is int and 0<=k<=18 and m in ('half_even','half_up') and t>=0,'display policy')
 r=solve(d['system']);out=dict(status=r['status'],digits=k,mode=m,tolerance=str(t),exact_particular=r['particular'],display=None,rounded_residual=None,rounded_satisfies_exact=None,rounded_within_tolerance=None,scope='Rounded display is not a replacement for exact solution. Underdetermined uses the stated particular only.')
 if r['particular'] is None:return out
 scale=10**k;units=[closest(F(x)*scale,m) for x in r['particular']];rounded=[F(x,scale) for x in units]
 A=d['system']['matrix'];b=d['system']['rhs'];res=[sum(num(x)*y for x,y in zip(a,rounded))-num(t) for a,t in zip(A,b)]
 out.update(display=[fmt(x,k) for x in units],rounded_residual=[str(x) for x in res],rounded_satisfies_exact=not any(res),rounded_within_tolerance=all(abs(x)<=t for x in res),per_equation_within=[abs(x)<=t for x in res])
 return out
if __name__=='__main__':
 try:
  raw=sys.stdin.read(500001);need(len(raw)<=500000,'input bound');print(json.dumps(display(json.loads(raw,object_pairs_hook=unique)),sort_keys=True,indent=2))
 except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
