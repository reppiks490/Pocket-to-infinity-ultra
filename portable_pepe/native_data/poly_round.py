"""Literal decimal display for exact polynomial query receipts."""
import json,sys,hashlib
from pathlib import Path
from fractions import Fraction as F
from poly_interp import interpolate,rational,need,unique
from interval_round import closest,fmt
PINS={'poly_interp.py':'db94100a897655e112e5c5b96168de777d1b228fa87fdab2ef1e2d964a2e99bf','interval_round.py':'42507c920ce5e1802a915357a3dec47524159f6d99830f4d995af3603b38befd'}
def report(d):
 for p,h in PINS.items():need(hashlib.sha256(Path(__file__).with_name(p).read_bytes()).hexdigest()==h,'dependency mismatch')
 need(type(d)is dict and set(d)=={'data','digits','mode','tolerance'},'schema')
 k,m,t=d['digits'],d['mode'],rational(d['tolerance']);need(type(k)is int and 0<=k<=18 and m in ('half_even','half_up') and t>=0,'policy')
 a=interpolate(d['data']);rows=[]
 for q in a['queries']:
  if q['y'] is None:rows.append(dict(q,display=None,residual=None,within_tolerance=None));continue
  y=F(q['y']);n=closest(y*10**k,m);res=F(n,10**k)-y
  rows.append(dict(q,display=fmt(n,k),residual=str(res),within_tolerance=abs(res)<=t))
 return dict(digits=k,mode=m,tolerance=str(t),queries=rows,scope='Display residual against exact interpolant only; not model accuracy or forecast validation.')
if __name__=='__main__':
 try:
  raw=sys.stdin.read(65537);need(len(raw)<=65536,'input bound');print(json.dumps(report(json.loads(raw,object_pairs_hook=unique)),sort_keys=True,indent=2))
 except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
