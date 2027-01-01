"""Exact reference-based tolerance audit for supplied abstract numeric pairs."""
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
def tolerances(d):
    a=parse(d['absolute']);r=parse(d['relative'])
    if a<0 or r<0:raise ValueError('negative tolerance')
    return a,r
def compare(reference,candidate,a,r):
    if a<0 or r<0:raise ValueError('negative tolerance')
    delta=candidate-reference;error=abs(delta);relative_limit=r*abs(reference);limit=max(a,relative_limit)
    rel=str(error/abs(reference)) if reference else None
    governing='absolute' if a>relative_limit else 'relative' if relative_limit>a else 'both'
    return dict(reference=str(reference),candidate=str(candidate),signed_error=str(delta),abs_error=str(error),relative_error=rel,absolute_limit=str(a),relative_limit=str(relative_limit),limit=str(limit),margin=str(limit-error),within=error<=limit,absolute_pass=error<=a,relative_pass=error<=relative_limit,governing=governing)
def evaluate(d):
    if type(d) is not dict or set(d)!={'pairs','absolute','relative'} or type(d['pairs']) is not list or not 1<=len(d['pairs'])<=128:raise ValueError('schema')
    a,r=tolerances(d);out=[]
    for i,p in enumerate(d['pairs']):
        if type(p) is not dict or set(p)!={'reference','candidate'}:raise ValueError('pair schema')
        out.append(dict(index=i,**compare(parse(p['reference']),parse(p['candidate']),a,r)))
    n=len(out);passed=sum(x['within'] for x in out)
    return dict(count=n,absolute=str(a),relative=str(r),passed=passed,failed=n-passed,pass_fraction=str(Fraction(passed,n)),max_abs_error=str(max(Fraction(x['abs_error']) for x in out)),records=out,scope='Supplied abstract reference and candidate pairs. Pass iff |candidate-reference| <= max(absolute,relative*|reference|); reference zero relative error unavailable, relative limit zero. Directional reference policy, not symmetric. No inferred tolerance, units, safety-critical, physical or financial interpretation.')
if __name__=='__main__':
    try:print(json.dumps(evaluate(load(sys.stdin.read(65537))),indent=2,sort_keys=True,allow_nan=False))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
