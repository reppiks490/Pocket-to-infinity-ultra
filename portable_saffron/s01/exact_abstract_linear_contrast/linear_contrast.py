"""Exact supplied abstract signed linear contrasts with cancellation audit."""
import json,re,sys
from fractions import Fraction as F
NUM=re.compile(r'[+-]?(?:[0-9]{1,12}(?:\.[0-9]{1,12})?|[0-9]{1,12}/[1-9][0-9]{0,11})\Z')
ID=re.compile(r'[A-Za-z][A-Za-z0-9_-]{0,31}\Z')
def parse(v):
    if not isinstance(v,str) or not NUM.fullmatch(v):raise ValueError('bounded rational required')
    return F(v)
def bounded(v):
    if v.numerator.bit_length()>3300 or v.denominator.bit_length()>3300:raise ValueError('exact aggregate size')
    return v
def load(s):
    if len(s)>65536:raise ValueError('input size')
    def pairs(xs):
        d={}
        for k,v in xs:
            if k in d:raise ValueError('duplicate key')
            d[k]=v
        return d
    def bad(_):raise ValueError('nonfinite')
    return json.loads(s,object_pairs_hook=pairs,parse_constant=bad)
def settings(d):
    if not isinstance(d,dict) or set(d)!={'rows','contrasts'}:raise ValueError('schema')
    rows,cs=d['rows'],d['contrasts']
    if not isinstance(rows,list) or not 1<=len(rows)<=32 or not isinstance(cs,list) or not 1<=len(cs)<=16:raise ValueError('bounds')
    ids=[]
    for row in rows:
        if not isinstance(row,dict) or set(row)!={'id','value'} or not isinstance(row['id'],str) or not ID.fullmatch(row['id']) or row['id'] in ids:raise ValueError('row identity')
        ids.append(row['id'])
    seen=set()
    for c in cs:
        if not isinstance(c,dict) or set(c)!={'id','weights'} or not isinstance(c['id'],str) or not ID.fullmatch(c['id']) or c['id'] in seen:raise ValueError('contrast identity')
        seen.add(c['id'])
        if not isinstance(c['weights'],dict) or set(c['weights'])!=set(ids):raise ValueError('explicit weight per row')
    return rows,cs,ids
def calculate(values,weights):
    products=[bounded(a*b) for a,b in zip(values,weights)];total=bounded(sum(products,F(0)));pos=bounded(sum((v for v in products if v>0),F(0)));neg=bounded(sum((v for v in products if v<0),F(0)));absolute=bounded(pos-neg);ws=bounded(sum(weights,F(0)))
    return dict(total=str(total),positive=str(pos),negative=str(neg),absolute=str(absolute),weight_sum=str(ws),offset_invariant=ws==0,cancellation_fraction=str(bounded(1-abs(total)/absolute)) if absolute else None,contributions=list(map(str,products)))
def evaluate(d):
    rows,cs,ids=settings(d);values=[parse(x['value']) for x in rows];out=[]
    for c in cs:
        w=[parse(c['weights'][k]) for k in ids];out.append(dict(id=c['id'],weights=list(map(str,w)),**calculate(values,w)))
    return dict(rows=[dict(id=k,value=str(v)) for k,v in zip(ids,values)],contrasts=out,scope='Supplied abstract signed weighted linear contrasts only. Zero sum of weights means common offset cancels exactly. No fitted weights, inference, comparison of people, prediction, financial, physical or time interpretation.')
if __name__=='__main__':
    try:print(json.dumps(evaluate(load(sys.stdin.read(65537))),sort_keys=True,indent=2))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
