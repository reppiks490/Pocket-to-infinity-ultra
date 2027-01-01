"""Inert canonical typed CSV for supplied abstract signed linear contrasts."""
import csv,io,json,sys
from linear_contrast import load
from sparse_linear_contrast import sparse,STATES
METRICS=('known_total','total','positive','negative','absolute','weight_sum','cancellation_fraction')
FIELDS=('kind','id','detail','row_id','contrast_id','present','raw','state','value','weight','contribution','contribution_state','determined_contributions','undetermined_contributions','observed_nonzero_weight','zero_weight_count','complete','offset_invariant')+METRICS+tuple(k+'_display' for k in METRICS)+tuple(k+'_display_delta' for k in METRICS)+('contribution_display','contribution_display_delta','reconciliation_delta','known_reconciliation_delta','independent_sum_display','known_independent_sum_display')
MAX_ROWS=568
def dump(v):return json.dumps(v,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False)
def rows(d):
    r=sparse(d)
    for k in ('places','mode','scope'):yield dict(kind='summary',id=k,detail=r[k])
    for k in STATES:yield dict(kind='state',state=k,detail=r['counts'][k])
    for x in r['rows']:yield dict(kind='row',**x)
    for c in r['contrasts']:
        s=dict(kind='contrast',**{k:v for k,v in c.items() if k in FIELDS and k!='contribution_display'})
        for k in METRICS:
            a=c['known_total_display'] if k=='known_total' else c['display'][k]
            s[k+'_display']=a['display'] if a else None
            s[k+'_display_delta']=a['display_minus_exact'] if a else None
        for k,prefix in [('reconciliation',''),('known_reconciliation','known_')]:
            a=c[k]
            s[prefix+'reconciliation_delta']=a['display_sum_minus_rounded_exact'] if a else None
            s[prefix+'independent_sum_display']=a['independent_sum_display'] if a else None
        yield s
        for i,x in enumerate(r['rows']):
            a=c['contribution_display'][i]
            yield dict(kind='term',row_id=x['id'],contrast_id=c['id'],weight=c['weights'][i],contribution=c['contributions'][i],contribution_state=c['contribution_states'][i],contribution_display=a['display'] if a else None,contribution_display_delta=a['display_minus_exact'] if a else None)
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
    if not 11<=len(out)<=MAX_ROWS:raise ValueError('row count')
    return out
if __name__=='__main__':
    try:sys.stdout.buffer.write(export(load(sys.stdin.read(65537))).encode())
    except (ValueError,TypeError,UnicodeError,RecursionError,csv.Error) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
