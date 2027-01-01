"""Synthetic points/percentage threshold arithmetic with explicit display policy."""
from fractions import Fraction
import json,re,sys
DEC=re.compile(r"(?:0|[1-9][0-9]{0,2})(?:\.[0-9]{1,12})?\Z")
def threshold(t):
    if type(t) is not str or not DEC.fullmatch(t) or Fraction(t)>100:raise ValueError("threshold percent 0..100 required")
    return Fraction(t)
def policy(places,mode):
    if type(places) is not int or not 0<=places<=6 or mode not in ("half_even","half_up"):raise ValueError("display policy")
def summary(ratio,t,places,mode):
    if type(ratio) is not Fraction or not 0<=ratio<=1:raise ValueError("score ratio")
    t=threshold(t);policy(places,mode)
    percent=ratio*100;scale=10**places;x=percent*scale
    q,r=divmod(x.numerator,x.denominator)
    if 2*r>x.denominator or (2*r==x.denominator and (mode=="half_up" or q%2)):q+=1
    display=str(q).zfill(places+1)
    if places:display=display[:-places]+"."+display[-places:]
    exact=percent>=t;rounded=Fraction(q,scale)>=t
    return {"percent_exact":str(percent),"threshold_exact":str(t),"display_percent":display,"meets_exact":exact,"meets_display":rounded,"rounding_changes_threshold":exact!=rounded,"mode":mode,"places":places}
def evaluate(a):
    if type(a) is not dict or set(a)!={"earned","maximum","threshold_percent","places","mode"}:raise ValueError("score schema")
    e,m=a["earned"],a["maximum"]
    if type(e) is not int or type(m) is not int or not 0<=e<=m<=10**12 or m==0:raise ValueError("integer point bounds")
    return summary(Fraction(e,m),a["threshold_percent"],a["places"],a["mode"])
def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError("duplicate key")
        d[k]=v
    return d
def parse(s):
    if len(s)>500000:raise ValueError("input limit")
    return json.loads(s,object_pairs_hook=unique,parse_constant=lambda _:(_ for _ in ()).throw(ValueError("nonfinite")))
if __name__=="__main__":
    try:print(json.dumps(evaluate(parse(sys.stdin.read(500001))),sort_keys=True,indent=2))
    except (ValueError,TypeError,RecursionError) as exc:print(str(exc),file=sys.stderr);raise SystemExit(2)
