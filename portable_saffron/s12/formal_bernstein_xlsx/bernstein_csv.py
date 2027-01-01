"""Canonical inert JSON-cell CSV for sparse formal Bernstein enclosure."""
import csv,io,json,sys
from bernstein import load
from sparse_bernstein import sparse,STATES,BOUND_NAMES
FIELDS=('kind','field','detail','index','present','raw','state','value','bernstein','left','right','t','required_coefficients','required_observed','known_contribution','full_value','half','half_bounds','exact_low','exact_high','display_low','display_high','overhang_low','overhang_high','display_width','exact_width')
META=('declared_coefficients','observed_coefficients','coverage','complete','degree','degree_padding','places','scope')
MAX_ROWS=107
def dump(v):return json.dumps(v,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False)
def rows(d):
    r=sparse(d)
    for k in META:yield dict(kind='summary',field=k,detail=r[k])
    for k in STATES:yield dict(kind='state',state=k,detail=r['counts'][k])
    for x in r['records']:yield dict(kind='coefficient',**x)
    for i in range(r['degree']+1):yield dict(kind='basis',index=i,**{k:r[k][i] if r[k] is not None else None for k in ('bernstein','left','right')})
    for name in BOUND_NAMES:
        b=r['display_bounds'][name] if r['display_bounds'] is not None else None
        yield dict(kind='bound',field=name,exact_low=b['exact'][0] if b else None,exact_high=b['exact'][1] if b else None,display_low=b['display'][0] if b else None,display_high=b['display'][1] if b else None,overhang_low=b['overhang'][0] if b else None,overhang_high=b['overhang'][1] if b else None,display_width=b['display_width'] if b else None,exact_width=b['exact_width'] if b else None)
    for x in r['queries']:yield dict(kind='query',**x)
def export(d):
    s=io.StringIO(newline='');w=csv.writer(s,lineterminator='\r\n');w.writerow(FIELDS)
    for r in rows(d):
        v=[dump(r.get(k)) for k in FIELDS]
        if any(len(x)>4096 for x in v):raise ValueError('cell bound')
        w.writerow(v)
    return s.getvalue()
def read_rows(s):
    if not isinstance(s,str) or len(s)>10_000_000:raise ValueError('CSV size')
    r=csv.reader(io.StringIO(s,newline=''),strict=True)
    if tuple(next(r,[]))!=FIELDS:raise ValueError('columns')
    out=[]
    for row in r:
        if len(row)!=len(FIELDS) or len(out)>=MAX_ROWS or any(len(x)>4096 for x in row):raise ValueError('shape')
        def bad(_):raise ValueError('nonfinite')
        v=[json.loads(x,parse_constant=bad) for x in row]
        if [dump(x) for x in v]!=row:raise ValueError('noncanonical JSON')
        out.append(dict(zip(FIELDS,v)))
    if not 20<=len(out)<=MAX_ROWS:raise ValueError('row count')
    return out
if __name__=='__main__':
    try:sys.stdout.buffer.write(export(load(sys.stdin.read(65537))).encode())
    except (ValueError,TypeError,UnicodeError,RecursionError,csv.Error) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
