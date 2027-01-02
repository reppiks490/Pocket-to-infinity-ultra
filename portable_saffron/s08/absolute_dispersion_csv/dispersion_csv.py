"""Canonical JSON-cell interchange for sparse absolute dispersion evidence."""
import csv,io,json,sys
from dispersion import load
from sparse_dispersion import sparse,STATES
from dispersion_display import METRICS
FIELDS=('kind','field','detail','index','present','raw','state','value','observed_subset_index','absolute_from_mean','absolute_from_median','value_display','mean_distance_display','median_distance_display','observed_exact','full_exact','observed_display','full_display','observed_cf','full_cf','observed_delta','full_delta')
META=('declared','observed','coverage','complete','places','mode','scope')
MAX_ROWS=146
def dump(v):return json.dumps(v,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False)
def rows(d):
    r=sparse(d);o=r['observed_subset'];f=r['full_metrics']
    for k in META:yield dict(kind='summary',field=k,detail=r[k])
    for k in STATES:yield dict(kind='state',state=k,detail=r['counts'][k])
    for k in METRICS:
        yield dict(kind='metric',field=k,observed_exact=o[k] if o else None,full_exact=f[k] if f else None,
            observed_display=o['display'][k] if o else None,full_display=f['display'][k] if f else None,
            observed_cf=o['counterfactual_round_first'][k] if o else None,full_cf=f['counterfactual_round_first'][k] if f else None,
            observed_delta=o['counterfactual_delta'][k] if o else None,full_delta=f['counterfactual_delta'][k] if f else None)
    by_index={x['original_index']:x for x in o['rows']} if o else {}
    for x in r['records']:
        q=by_index.get(x['index'],{})
        yield dict(kind='record',**x,observed_subset_index=q.get('index'),absolute_from_mean=q.get('absolute_from_mean'),absolute_from_median=q.get('absolute_from_median'),value_display=q.get('display'),mean_distance_display=q.get('mean_distance_display'),median_distance_display=q.get('median_distance_display'))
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
    if not 19<=len(out)<=MAX_ROWS:raise ValueError('row count')
    return out
if __name__=='__main__':
    try:sys.stdout.buffer.write(export(load(sys.stdin.read(65537))).encode())
    except (ValueError,TypeError,UnicodeError,RecursionError,csv.Error) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
