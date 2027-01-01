"""Inert canonical typed table for finite formal recurrence receipt."""
import csv,io,json,sys
from recurrence import load
from sparse_recurrence import sparse,STATES
WEIGHTS=tuple('w'+str(i) for i in range(8))
FIELDS=('kind','index','lag','id','detail','present','raw','state','constant','exact','display','display_residual','independent_sum_display','rounded_exact_display','reconciliation_residual')+WEIGHTS
META=('order','terms','bias','places','mode','exact_terms','scope')
MAX_ROWS=276
def dump(v):return json.dumps(v,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False)
def formrow(f,d):
    return dict(constant=f['constant'],exact=f['exact'],display=d['display'] if d else None,display_residual=d['display_minus_exact'] if d else None,**dict(zip(WEIGHTS,f['unknown_weights'])))
def rows(d):
    r=sparse(d)
    for k in META:yield dict(kind='summary',id=k,detail=r[k])
    for k in STATES:yield dict(kind='state',state=k,detail=r['counts'][k])
    for x in r['input_records']:yield dict(kind='seed',**x)
    for i,c in enumerate(r['coefficients']):yield dict(kind='coefficient',index=i,exact=c)
    for i,(f,z) in enumerate(zip(r['forms'],r['value_display'])):yield dict(kind='term',index=i,**formrow(f,z))
    for row in r['rows']:
        for j,(f,z) in enumerate(zip(row['contribution_forms'],row['contribution_display'])):yield dict(kind='contribution',index=row['index'],lag=j+1,**formrow(f,z))
        z=row['reconciliation'] or {}
        yield dict(kind='reconciliation',index=row['index'],exact=row['value'],independent_sum_display=z.get('independent_sum_display'),rounded_exact_display=z.get('rounded_exact_display'),reconciliation_residual=z.get('display_sum_minus_rounded_exact'))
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
    if not 15<=len(out)<=MAX_ROWS:raise ValueError('row count')
    return out
if __name__=='__main__':
    try:sys.stdout.buffer.write(export(load(sys.stdin.read(65537))).encode())
    except (ValueError,TypeError,UnicodeError,RecursionError,csv.Error) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
