"""Canonical inert JSON-cell CSV for sparse pair tolerance audit."""
import csv,io,json,sys
from pair_tolerance import load
from sparse_tolerance import sparse,STATES,FIELDS as RECORD_FIELDS
FIELDS=('kind','field','detail','index','ref_present','ref_raw','ref_state','can_present','can_raw','can_state')+RECORD_FIELDS
META=('pairs','absolute','relative','places','mode','observed_pairs','coverage','complete','observed_passed','observed_failed','observed_pass_fraction','observed_max_abs_error','observed_display_passed','apparent_false_pass','apparent_false_fail','full_passed','full_failed','full_display_passed','full_max_abs_error','scope')
MAX_ROWS=158
def dump(v):return json.dumps(v,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False)
def rows(d):
    r=sparse(d)
    for k in META:yield dict(kind='summary',field=k,detail=r[k])
    for k in STATES:yield dict(kind='state',field='reference',ref_state=k,detail=r['reference_counts'][k])
    for k in STATES:yield dict(kind='state',field='candidate',can_state=k,detail=r['candidate_counts'][k])
    for x in r['records']:yield dict(kind='pair',**x)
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
    if not 31<=len(out)<=MAX_ROWS:raise ValueError('row count')
    return out
if __name__=='__main__':
    try:sys.stdout.buffer.write(export(load(sys.stdin.read(65537))).encode())
    except (ValueError,TypeError,UnicodeError,RecursionError,csv.Error) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
