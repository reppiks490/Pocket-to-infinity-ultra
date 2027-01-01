"""Exact finite decimal representability audit for ordinary supplied rational values."""
import json,re,sys
from fractions import Fraction
TOKEN=re.compile(r'[+-]?(?:[0-9]{1,12}(?:\.[0-9]{1,12})?|[0-9]{1,12}/[1-9][0-9]{0,11})\Z')
def parse(x):
    if not isinstance(x,str) or not TOKEN.fullmatch(x):raise ValueError('bounded rational token')
    return Fraction(x)
def load(s):
    if len(s)>65536:raise ValueError('input size')
    def unique(items):
        d={}
        for k,v in items:
            if k in d:raise ValueError('duplicate key')
            d[k]=v
        return d
    def bad(_):raise ValueError('nonfinite')
    return json.loads(s,object_pairs_hook=unique,parse_constant=bad)
def fixed(integer,places):
    sign='-' if integer<0 else '';digits=str(abs(integer)).zfill(places+1)
    return sign+(digits[:-places]+'.'+digits[-places:] if places else digits)
def describe(x):
    rest=x.denominator;a=b=0
    while rest%2==0:rest//=2;a+=1
    while rest%5==0:rest//=5;b+=1
    end=rest==1;places=max(a,b) if end else None
    dec=fixed(x.numerator*10**places//x.denominator,places) if end else None
    return dict(exact=str(x),denominator=str(x.denominator),power_two=a,power_five=b,residual_denominator=str(rest),terminates=end,minimum_places=places,decimal=dec)
def evaluate(d):
    if type(d) is not dict or set(d)!={'values','places'} or type(d['values']) is not list or not 1<=len(d['values'])<=128 or type(d['places']) is not int or not 0<=d['places']<=40:raise ValueError('schema')
    out=[]
    for i,v in enumerate(d['values']):
        a=describe(parse(v));a.update(index=i,raw=v,fits_places=a['terminates'] and a['minimum_places']<=d['places']);out.append(a)
    return dict(count=len(out),places=d['places'],terminating_count=sum(x['terminates'] for x in out),fits_count=sum(x['fits_places'] for x in out),records=out,scope='Exact finite decimal representability of supplied ordinary rational tokens; not a rounded approximation or inferred precision. Repeating decimal is unavailable as finite text. No physical/financial interpretation.')
if __name__=='__main__':
    try:print(json.dumps(evaluate(load(sys.stdin.read(65537))),indent=2,sort_keys=True,allow_nan=False))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
