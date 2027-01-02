"""Exact contiguous row budget planning for literal static spreadsheet parts."""
import json,sys
MAX_ROW_UNITS=32*4096
def load(s):
    if len(s)>65536:raise ValueError('input size')
    def pairs(items):
        d={}
        for k,v in items:
            if k in d:raise ValueError('duplicate key')
            d[k]=v
        return d
    return json.loads(s,object_pairs_hook=pairs)
def plan(d):
    if type(d) is not dict or set(d)!={'header_units','row_units','row_limit','unit_limit'}:raise ValueError('schema')
    h,rows,L,U=(d[k] for k in ('header_units','row_units','row_limit','unit_limit'))
    if type(h) is not int or not 0<=h<=MAX_ROW_UNITS or type(L) is not int or not 1<=L<=127 or type(U) is not int or not h<=U<=250000 or U<1 or type(rows) is not list or not 1<=len(rows)<=512 or any(type(x) is not int or not 0<=x<=MAX_ROW_UNITS for x in rows):raise ValueError('bounds')
    if any(h+x>U for x in rows):raise ValueError('single row exceeds text budget with header')
    result=[];start=0;count=0;used=h
    def close(reason):
        result.append(dict(part=len(result)+1,start=start,end_exclusive=start+count,data_rows=count,literal_units=used,data_units=used-h,row_slack=L-count,unit_slack=U-used,reason=reason))
    for i,u in enumerate(rows):
        reasons=[]
        if count==L:reasons.append('rows')
        if used+u>U:reasons.append('units')
        if reasons:
            close('+'.join(reasons));start=i;count=0;used=h
        count+=1;used+=u
    close('end')
    return dict(header_units=h,row_limit=L,unit_limit=U,declared_rows=len(rows),total_data_units=sum(rows),part_count=len(result),repeated_header_units=h*len(result),total_literal_units=sum(rows)+h*len(result),parts=result,scope='Exact ordered contiguous partition of supplied literal UTF-16 row-unit totals. Budgets no greater than 127 data rows and 250000 units including repeated header. Minimum part count under these nonnegative fixed-order constraints; no cell content validation or actual Office claim.')
if __name__=='__main__':
    try:print(json.dumps(plan(load(sys.stdin.read(65537))),sort_keys=True,indent=2,allow_nan=False))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
