"""Reassemble explicit inert literal row arrays from canonical budget parts."""
import json,re,sys
from literal_grid_units import measure,parse,MAX_JSON
from budget_reconcile import reconcile
def reassemble(d):
    if type(d) is not dict or set(d)!={'header','data_rows','source_sha256','parts'}:raise ValueError('schema')
    h,n,sha,parts=(d[k] for k in ('header','data_rows','source_sha256','parts'))
    if type(n) is not int or not 1<=n<=512 or type(sha) is not str or not re.fullmatch('[0-9a-f]{64}',sha) or type(parts) is not list or not 1<=len(parts)<=512:raise ValueError('bounds')
    if type(h) is not list or not 1<=len(h)<=32:raise ValueError('header')
    rows=[];obs=[]
    for i,p in enumerate(parts,1):
        if type(p) is not dict or set(p)!={'part','start','end_exclusive','header','rows'}:raise ValueError('part schema')
        a,z,r=p['start'],p['end_exclusive'],p['rows']
        if type(p['part']) is not int or p['part']!=i or type(a) is not int or type(z) is not int or a!=len(rows) or not a<z<=n:raise ValueError('part order or gap')
        if type(p['header']) is not list or p['header']!=h:raise ValueError('repeated header mismatch')
        if type(r) is not list or len(r)!=z-a or not 1<=len(r)<=127:raise ValueError('part row count')
        m=measure(dict(header=h,rows=r))
        if m['total_source_units']>250000:raise ValueError('part literal budget')
        rows.extend(r);obs.append(dict(part=i,start=a,end_exclusive=z,data_rows=len(r),literal_units=m['total_source_units']))
    if len(rows)!=n:raise ValueError('missing rows')
    grid=dict(header=h,rows=rows);m=measure(grid)
    if m['source_sha256']!=sha:raise ValueError('source literal digest mismatch')
    c=reconcile(dict(budget=dict(header_units=m['header_units'],row_units=m['row_units'],row_limit=127,unit_limit=250000),observed_parts=obs))
    if not c['canonical_match']:raise ValueError('noncanonical parts')
    return dict(grid=grid,source_sha256=sha,part_count=len(parts),data_rows=n,columns=m['columns'],scope='Exact reconstruction of explicit literal arrays versus supplied original canonical source digest; no external archive input, authentication, formula evaluation or application-level claim.')
if __name__=='__main__':
    try:print(json.dumps(reassemble(parse(sys.stdin.read(MAX_JSON+1))),ensure_ascii=False,sort_keys=True,indent=2))
    except (ValueError,TypeError,UnicodeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
