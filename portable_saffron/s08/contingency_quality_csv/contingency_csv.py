"""Canonical inert JSON-cell CSV for sparse abstract count-table audit."""
import csv,io,json,sys
from contingency import load
from sparse_contingency import sparse,STATES,FIELDS as RECORD_FIELDS
FIELDS=('kind','field','detail','index','declared_cells','observed_cells','coverage','observed_total','full_total','display_total','display_error','row','column','present','raw','state','count','expected','residual','contribution','display_expected','display_tie')
META=('rows','columns','declared_cells','observed_cells','coverage','complete','observed_total','full_total','places','mode','zero_expected_cells','descriptive_chi_square','display_total','display_total_error','scope')
MAX_ROWS=308
def dump(v):return json.dumps(v,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False)
def rows(d):
    r=sparse(d)
    for k in META:yield dict(kind='summary',field=k,detail=r[k])
    for k in STATES:yield dict(kind='state',state=k,detail=r['counts'][k])
    for x in r['row_margins']:yield dict(kind='row_margin',**x)
    for x in r['column_margins']:yield dict(kind='column_margin',**x)
    for x in r['cells']:yield dict(kind='cell',**x)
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
    if not 28<=len(out)<=MAX_ROWS:raise ValueError('row count')
    return out
if __name__=='__main__':
    try:sys.stdout.buffer.write(export(load(sys.stdin.read(65537))).encode())
    except (ValueError,TypeError,UnicodeError,RecursionError,csv.Error) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
