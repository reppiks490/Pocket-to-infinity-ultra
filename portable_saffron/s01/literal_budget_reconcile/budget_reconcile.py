"""Compare explicit observed numerical part receipts with authoritative row costs."""
import json,sys
from row_budget import plan
FIELDS={'part','start','end_exclusive','data_rows','literal_units'}
def parse(s):
    if len(s)>262144:raise ValueError('size')
    def pairs(xs):
        d={}
        for k,v in xs:
            if k in d:raise ValueError('duplicate key')
            d[k]=v
        return d
    return json.loads(s,object_pairs_hook=pairs)
def project(p):return {k:p[k] for k in FIELDS}
def reconcile(d):
    if type(d) is not dict or set(d)!={'budget','observed_parts'}:raise ValueError('schema')
    b=d['budget'];expected=plan(b);obs=d['observed_parts'];rows=b['row_units'];n=len(rows)
    if type(obs) is not list or len(obs)>512:raise ValueError('part count')
    hits=[0]*n;seen=set();receipts=[];previous=0
    for i,o in enumerate(obs,1):
        if type(o) is not dict or set(o)!=FIELDS or any(type(v) is not int or not 0<=v<=100000000 for v in o.values()):raise ValueError('part schema')
        p,a,z=o['part'],o['start'],o['end_exclusive'];issues=[];units=None
        if p!=i:issues.append('part_sequence')
        if p in seen:issues.append('duplicate_part')
        seen.add(p)
        if a!=previous:issues.append('order_or_gap')
        previous=z
        if not 0<=a<z<=n:issues.append('interval_bounds')
        else:
            for j in range(a,z):hits[j]+=1
            count=z-a;units=b['header_units']+sum(rows[a:z])
            if count!=o['data_rows']:issues.append('row_count')
            if units!=o['literal_units']:issues.append('literal_count')
            if count>b['row_limit']:issues.append('row_budget')
            if units>b['unit_limit']:issues.append('unit_budget')
        receipts.append(dict(observed=o,computed_literal_units=units,issues=issues))
    missing=[i for i,h in enumerate(hits) if h==0];overlap=[i for i,h in enumerate(hits) if h>1]
    complete=not missing and not overlap
    feasible=complete and not any(r['issues'] for r in receipts)
    canonical=feasible and obs==[project(p) for p in expected['parts']]
    return dict(expected_parts=expected['part_count'],observed_parts=len(obs),covered_rows=sum(h>0 for h in hits),missing_rows=missing,overlapping_rows=overlap,coverage_complete=complete,feasible_ordered=feasible,canonical_match=canonical,receipts=receipts,scope='Numeric receipt reconciliation only. Counts and intervals are not proof of literal content or workbook integrity. Noncanonical feasible partitions remain distinct from the minimum contiguous plan.')
if __name__=='__main__':
    try:print(json.dumps(reconcile(parse(sys.stdin.read(262145))),indent=2,sort_keys=True))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
