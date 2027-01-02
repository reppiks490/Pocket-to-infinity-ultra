"""Typed inert CSV projection from reviewed reconciliation producers."""
import csv,io,json,sys
from budget_delta import report
from sparse_part_coverage import coverage
from budget_reconcile import parse
FIELDS=('kind','part','start','end_exclusive','state','expected_rows','claimed_rows','computed_units','claimed_units','delta','relative_exact','relative_display','issues','covered_rows','complete','canonical')
def records(d):
    if type(d) is not dict or set(d)!={'kind','data'}:raise ValueError('schema')
    if d['kind']=='delta':
        a=report(d['data']);r=a['reconciliation']
        rows=[dict(kind='summary',delta=a['known_delta'],computed_units=a['known_computed_units'],claimed_units=a['known_claimed_units'],covered_rows=r['covered_rows'],complete=r['coverage_complete'],canonical=r['canonical_match'])]
        for x,y in zip(r['receipts'],a['deltas']):
            o=x['observed'];v=y['relative_percent']
            rows.append(dict(kind='part',part=o['part'],start=o['start'],end_exclusive=o['end_exclusive'],state='mismatch' if x['issues'] else 'matched_numeric',claimed_rows=o['data_rows'],computed_units=y['computed'],claimed_units=y['claimed'],delta=y['delta'],relative_exact=v['exact'] if v else None,relative_display=v['display'] if v else None,issues=';'.join(x['issues'])))
    elif d['kind']=='sparse':
        a=coverage(d['data']);rows=[dict(kind='summary',expected_rows=a['declared_rows'],covered_rows=a['matched_rows'],complete=a['full_canonical_match'],canonical=a['full_canonical_match'])]
        for x in a['details']:
            o=x['observed']
            rows.append(dict(kind='slot',part=x['part'],start=x['start'],end_exclusive=x['end_exclusive'],state=x['state'],expected_rows=x['expected_rows'],claimed_rows=o['data_rows'] if o else None,computed_units=x['expected_units'],claimed_units=o['literal_units'] if o else None,issues=';'.join(x['different_fields']) if x['different_fields'] is not None else None))
    else:raise ValueError('kind')
    return [[r.get(k) for k in FIELDS] for r in rows]
def encode(d):
    buf=io.StringIO(newline='');w=csv.writer(buf,lineterminator='\r\n');w.writerow(FIELDS)
    w.writerows([[json.dumps(x,ensure_ascii=True,allow_nan=False,separators=(',',':')) for x in r] for r in records(d)])
    return buf.getvalue()
def decode(s):
    if type(s) is not str or len(s)>1000000:raise ValueError('size')
    reader=csv.reader(io.StringIO(s,newline=''),strict=True)
    if next(reader,None)!=list(FIELDS):raise ValueError('header')
    a=[]
    for r in reader:
        if len(r)!=len(FIELDS) or len(a)>=513:raise ValueError('shape')
        x=[json.loads(v) for v in r]
        if any(type(v) not in (str,int,bool,type(None)) for v in x):raise ValueError('scalar')
        a.append(x)
    return a
if __name__=='__main__':
    try:sys.stdout.buffer.write(encode(parse(sys.stdin.read(262145))).encode())
    except (ValueError,TypeError,RecursionError,csv.Error) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
