"""Canonical JSON-cell CSV for abstract category pair evidence."""
import csv,io,json,sys
from category_pairs import load
from sparse_pairs import sparse,STATES
from pair_display import METRICS
FIELDS=('kind','field','detail','id','present','raw','state','count','observed_value','full_value','share','same_with','same_without','share_pct','same_with_pct','same_without_pct')
META=('declared','observed','coverage','complete','recorded_total','full_total','places','mode','scope')
SCALARS=('total','declared_categories','nonempty_categories','sum_count_squares','ordered_pairs_without','same_pairs_without','different_pairs_without',*METRICS,'effective_categories')
RECON=('share_sum_drift','same_with_contribution_drift','same_without_contribution_drift','with_complement_drift','without_complement_drift')
ROW_FIELDS=('share','same_with','same_without','share_pct','same_with_pct','same_without_pct')
MAX_ROWS=163
def dump(v):return json.dumps(v,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False)
def rows(d):
    r=sparse(d);o=r['observed_subset'];f=r['full_metrics']
    for k in META:yield dict(kind='summary',field=k,detail=r[k])
    for k in STATES:yield dict(kind='state',state=k,detail=r['counts'][k])
    for k in SCALARS:yield dict(kind='metric',field=k,observed_value=o[k] if o else None,full_value=f[k] if f else None)
    for group,ks in [('percentage_display',METRICS),('reconciliation',RECON)]:
        for k in ks:yield dict(kind=group,field=k,observed_value=o[group][k] if o else None,full_value=f[group][k] if f else None)
    byid={x['id']:x for x in o['rows']} if o else {}
    for x in r['records']:
        q=byid.get(x['id'],{});yield dict(kind='category',**x,**{k:q.get(k) for k in ROW_FIELDS})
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
    if not 36<=len(out)<=MAX_ROWS:raise ValueError('row count')
    return out
if __name__=='__main__':
    try:sys.stdout.buffer.write(export(load(sys.stdin.read(65537))).encode())
    except (ValueError,TypeError,UnicodeError,RecursionError,csv.Error) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
