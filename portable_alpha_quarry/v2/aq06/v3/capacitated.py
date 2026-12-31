"""Exact bounded synthetic unit-demand assignment with integer resource capacities."""
import functools,json,sys
MAX_BYTES=262144
def invalid(_=None):raise ValueError("invalid_request")
def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:invalid()
        d[k]=v
    return d
def solve(req):
    if type(req) is not dict or set(req)!={"costs","capacities"}:invalid()
    a,c=req["costs"],req["capacities"]
    if type(c) is not list or not 1<=len(c)<=8 or any(type(v) is not int or not 0<=v<=12 for v in c) or sum(c)>16:invalid()
    if type(a) is not list or not 1<=len(a)<=12:invalid()
    n,m=len(a),len(c)
    masks=[]
    for row in a:
        if type(row) is not list or len(row)!=m:invalid()
        mask=0
        for j,v in enumerate(row):
            if v is not None:
                if type(v) is not int or not -10**9<=v<=10**9:invalid()
                mask|=1<<j
        masks.append(mask)
    @functools.lru_cache(None)
    def best(i,remaining):
        if i==n:return 0
        ans=None
        for j,v in enumerate(a[i]):
            if v is None or not remaining[j]:continue
            q=remaining[:j]+(remaining[j]-1,)+remaining[j+1:]
            tail=best(i+1,q)
            if tail is not None:
                value=v+tail
                if ans is None or value<ans:ans=value
        return ans
    rem=tuple(c);cost=best(0,rem)
    if cost is None:
        # Unit-demand rows admit a feasible b-matching iff each row subset
        # has at least its cardinality in neighboring total capacity.
        unions=[0]*(1<<n)
        for subset in range(1,1<<n):
            bit=subset&-subset
            u=unions[subset^bit]|masks[bit.bit_length()-1];unions[subset]=u
            cols=[j for j in range(m) if u&(1<<j)]
            cap=sum(c[j] for j in cols);size=subset.bit_count()
            if cap<size:
                return {"status":"infeasible","witness":{"rows":[i for i in range(n) if subset&(1<<i)],"neighbor_columns":cols,"neighbor_capacity":cap,"deficiency":size-cap}}
        raise AssertionError("generalized Hall witness missing")
    columns=[]
    for i in range(n):
        for j,v in enumerate(a[i]):
            if v is None or not rem[j]:continue
            q=rem[:j]+(rem[j]-1,)+rem[j+1:]
            tail=best(i+1,q)
            if tail is not None and v+tail==best(i,rem):
                columns.append(j);rem=q;break
        else:raise AssertionError("reconstruction failed")
    return {"status":"optimal","cost":cost,"columns":columns,"used_capacities":[c[j]-rem[j] for j in range(m)],"remaining_capacities":list(rem)}
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES:invalid()
        req=json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=invalid)
        print(json.dumps(solve(req),separators=(",",":")));return 0
    except (ValueError,TypeError,UnicodeError,RecursionError):
        print('{"error":"invalid_request"}');return 2
if __name__=="__main__":sys.exit(main())
