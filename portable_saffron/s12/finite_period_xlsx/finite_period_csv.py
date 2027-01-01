"""Inert canonical typed CSV for finite abstract period coverage."""
import csv,io,json,sys
from finite_period import load
from sparse_finite_period import sparse,STATES
FIELDS=('kind','field','detail','index','present','raw','state','value','period','declared_direct_pairs','known_direct_pairs','direct_matches','direct_mismatches','direct_mismatch_indices','direct_coverage','observed_residues','declared_residues','conflicting_residues','witnesses','status','full_compatible','whole_repeats','complete_blocks','remainder')
META=('positions','observed_count','coverage','complete','least_verified_tested','least_not_disproven_tested','scope')
MAX_ROWS=204
def dump(v):return json.dumps(v,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False)
def rows(d):
    r=sparse(d)
    for k in META:yield dict(kind='summary',field=k,detail=r[k])
    for k in STATES:yield dict(kind='state',state=k,detail=r['counts'][k])
    for x in r['records']:yield dict(kind='position',**x)
    for x in r['candidates']:yield dict(kind='candidate',**x)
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
