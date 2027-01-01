"""Canonical inert typed CSV for complete-pair descriptive rank results."""
import csv,io,json,sys
from rank_agreement import load
from sparse_rank_agreement import sparse,STATES
FIELDS=('kind','id','detail','side','state','index','complete','x_present','x_raw','x_state','x_exact','y_present','y_raw','y_state','y_exact','rank_x','rank_y','centered_product','matched_index')
META=('declared_pairs','complete_pairs','coverage','complete_coverage','status','cross','sum_x_square','sum_y_square','sign','squared_agreement','full_sign','full_squared_agreement','places','mode','agreement_display','scope')
MAX_ROWS=len(META)+10+64
def dump(v):return json.dumps(v,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False)
def rows(d):
    r=sparse(d)
    for k in META:yield dict(kind='summary',id=k,detail=r[k])
    for side in ('x','y'):
        for k in STATES:yield dict(kind='state',side=side,state=k,detail=r[side+'_counts'][k])
    matched={x['source_index']:x for x in r['rows']}
    for x in r['input_records']:
        q=matched.get(x['index'],{})
        yield dict(kind='pair',index=x['index'],complete=x['complete'],**{side+'_'+k:v for side in ('x','y') for k,v in x[side].items()},rank_x=q.get('rank_x'),rank_y=q.get('rank_y'),centered_product=q.get('centered_product'),matched_index=q.get('index'))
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
    if not 27<=len(out)<=MAX_ROWS:raise ValueError('row count')
    return out
if __name__=='__main__':
    try:sys.stdout.buffer.write(export(load(sys.stdin.read(65537))).encode())
    except (ValueError,TypeError,UnicodeError,RecursionError,csv.Error) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
