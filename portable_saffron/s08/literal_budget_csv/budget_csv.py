"""Typed CSV projection of exact literal-row budget plans."""
import csv,io,json,sys,hashlib
from row_budget import load
from budget_display import report
from sparse_budget import coverage
FIELDS=('kind','run','part','start','end_exclusive','index','state','units','data_rows','literal_units','data_units','row_slack','unit_slack','reason','row_utilization','unit_utilization','known_infeasible','complete')
def records(d):
    if type(d) is not dict or set(d)!={'kind','data'}:raise ValueError('schema')
    if d['kind']=='full':
        a=report(d['data']);p=a['plan']
        rows=[dict(kind='summary',data_rows=p['declared_rows'],literal_units=p['total_literal_units'],data_units=p['total_data_units'],complete=True)]
        for x,u in zip(p['parts'],a['utilization']):
            rows.append(dict(kind='part',**x,row_utilization=u['rows']['display'],unit_utilization=u['units']['display']))
    elif d['kind']=='sparse':
        a=coverage(d['data'])
        rows=[dict(kind='summary',data_rows=a['declared_rows'],data_units=a['known_data_units'],complete=a['complete'],known_infeasible=bool(a['known_infeasible_rows']))]
        rows.extend(dict(kind='row',**x,known_infeasible=x['index'] in a['known_infeasible_rows']) for x in a['rows'])
        for i,r in enumerate(a['observed_runs'],1):
            rows.append(dict(kind='run',run=i,start=r['start'],end_exclusive=r['end_exclusive'],known_infeasible=bool(r['infeasible_rows'])))
            if r['plan'] is not None:
                for x in r['plan']['parts']:
                    y=dict(x);y['start']+=r['start'];y['end_exclusive']+=r['start'];rows.append(dict(kind='part',run=i,**y))
    else:raise ValueError('kind')
    return [[r.get(k) for k in FIELDS] for r in rows]
def encode(d):
    rows=records(d);buf=io.StringIO(newline='');w=csv.writer(buf,lineterminator='\r\n')
    w.writerow(FIELDS);w.writerows([[json.dumps(v,ensure_ascii=True,allow_nan=False,separators=(',',':')) for v in r] for r in rows])
    return buf.getvalue()
def decode(s):
    if type(s) is not str or len(s)>1000000:raise ValueError('CSV size')
    r=csv.reader(io.StringIO(s,newline=''),strict=True)
    if next(r,None)!=list(FIELDS):raise ValueError('header')
    rows=[]
    for line in r:
        if len(line)!=len(FIELDS) or len(rows)>=1537:raise ValueError('shape')
        vals=[json.loads(v) for v in line]
        if any(type(v) not in (str,int,bool,type(None)) for v in vals):raise ValueError('cell type')
        rows.append(vals)
    return rows
if __name__=='__main__':
    try:sys.stdout.buffer.write(encode(load(sys.stdin.read(65537))).encode('utf8'))
    except (ValueError,TypeError,RecursionError,csv.Error) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
