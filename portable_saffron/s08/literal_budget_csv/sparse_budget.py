"""Preserve missing literal row costs. Never bridge unknown data."""
import json,sys
from row_budget import plan,load,MAX_ROW_UNITS
def coverage(d):
    if type(d) is not dict or set(d)!={'header_units','rows','row_limit','unit_limit'}:raise ValueError('schema')
    cfg={k:d[k] for k in ('header_units','row_limit','unit_limit')}
    plan(dict(cfg,row_units=[0]))
    rows=d['rows']
    if type(rows) is not list or not 1<=len(rows)<=512:raise ValueError('rows')
    states={k:0 for k in ('absent','null','blank','invalid','observed')}
    details=[];runs=[];start=None;costs=[];infeasible=[]
    def close():
        if costs:
            bad=[start+i for i,x in enumerate(costs) if x+cfg['header_units']>cfg['unit_limit']]
            runs.append(dict(start=start,end_exclusive=start+len(costs),plan=None if bad else plan(dict(cfg,row_units=costs)),infeasible_rows=bad))
            infeasible.extend(bad)
    for i,row in enumerate(rows):
        if type(row) is not dict or not set(row)<= {'units'}:raise ValueError('row schema')
        v=row.get('units')
        if 'units' not in row:state='absent'
        elif v is None:state='null'
        elif type(v) is str and not v.strip():state='blank'
        elif type(v) is int and 0<=v<=MAX_ROW_UNITS:state='observed'
        else:state='invalid'
        states[state]+=1;details.append(dict(index=i,state=state,units=v if state=='observed' else None))
        if state=='observed':
            if start is None:start=i
            costs.append(v)
        else:
            close();start=None;costs=[]
    close()
    complete=states['observed']==len(rows)
    return dict(declared_rows=len(rows),coverage=states,known_data_units=sum(x['units'] for x in details if x['state']=='observed'),rows=details,observed_runs=runs,known_infeasible_rows=infeasible,complete=complete,full_plan=runs[0]['plan'] if complete and not infeasible else None,scope='Observed runs are independent hypothetical contiguous plans, not a full feasible schedule; no imputed costs, no bridging gaps. Run plan offsets relative to its start. Known individually infeasible rows explicitly listed.')
if __name__=='__main__':
    try:print(json.dumps(coverage(load(sys.stdin.read(65537))),sort_keys=True,indent=2))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
