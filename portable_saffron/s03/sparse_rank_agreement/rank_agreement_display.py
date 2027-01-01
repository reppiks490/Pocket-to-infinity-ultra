"""Certified signed square-root display using integer comparisons."""
import json,sys,math
from fractions import Fraction as F
from rank_agreement import evaluate,load
def settings(p,m):
    if type(p)is not int or not 0<=p<=18 or m not in ('half_even','half_up'):raise ValueError('display policy')
def fmt(n,p):
    s=str(abs(n)).zfill(p+1);return ('-' if n<0 else '')+(s if p==0 else s[:-p]+'.'+s[-p:])
def root_display(sq,sign,p,m):
    settings(p,m)
    if sq is None:return None
    a=F(sq)
    if not 0<=a<=1 or sign not in (-1,0,1) or (a==0)!=(sign==0):raise ValueError('signed square schema')
    scale=10**p;num=a.numerator*scale*scale;den=a.denominator
    q=math.isqrt(num//den);exact=q*q*den==num
    hi=q if exact else q+1
    cmp=4*num-den*(2*q+1)**2
    rounded=q+int(cmp>0 or cmp==0 and (m=='half_up' or q%2))
    lo,up=(-hi,-q) if sign<0 else (q,hi)
    return dict(outward_lower=fmt(lo,p),outward_upper=fmt(up,p),nearest=fmt(sign*rounded,p),exact_at_display=exact,midpoint_tie=cmp==0)
def project(r,p,m):
    return {**r,'places':p,'mode':m,'agreement_display':root_display(r['squared_agreement'],r['sign'],p,m)}
def display(d):
    if not isinstance(d,dict) or set(d)!={'pairs','places','mode'}:raise ValueError('schema')
    return project(evaluate({'pairs':d['pairs']}),d['places'],d['mode'])
if __name__=='__main__':
    try:print(json.dumps(display(load(sys.stdin.read(65537))),indent=2,sort_keys=True))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
