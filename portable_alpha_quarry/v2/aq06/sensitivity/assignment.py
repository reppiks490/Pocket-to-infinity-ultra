"""Bounded exact assignment solver; no external dependencies or side effects."""
import json, functools, sys
MAX_DIM=16
MAX_COST=10**9
MAX_BYTES=262144
def invalid(message="invalid_request"):
    raise ValueError(message)
def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out: invalid()
        out[k]=v
    return out
def solve(req):
    if type(req) is not dict or set(req)!={"costs"}: invalid()
    costs=req["costs"]
    if type(costs) is not list or not 1<=len(costs)<=MAX_DIM: invalid()
    if type(costs[0]) is not list or not 1<=len(costs[0])<=MAX_DIM: invalid()
    n,m=len(costs),len(costs[0])
    masks=[]
    for row in costs:
        if type(row) is not list or len(row)!=m: invalid()
        mask=0
        for j,c in enumerate(row):
            if c is not None:
                if type(c) is not int or not -MAX_COST<=c<=MAX_COST: invalid()
                mask|=1<<j
        masks.append(mask)
    @functools.lru_cache(None)
    def best(mask):
        i=mask.bit_count()
        if i==n: return 0
        choices=masks[i]&~mask
        ans=None
        while choices:
            edge=choices&-choices
            choices^=edge
            j=edge.bit_length()-1
            tail=best(mask|edge)
            if tail is not None:
                val=costs[i][j]+tail
                if ans is None or val<ans: ans=val
        return ans
    optimum=best(0)
    if optimum is None:
        # Hall's theorem: no matching covering every row iff some nonempty subset S
        # has fewer eligible columns in its union N(S) than members.
        unions=[0]*(1<<n)
        for s in range(1,1<<n):
            low=s&-s
            neighbors=unions[s^low]|masks[low.bit_length()-1]
            unions[s]=neighbors
            if neighbors.bit_count()<s.bit_count():
                return {"status":"infeasible","witness":{"rows":[i for i in range(n) if s&(1<<i)],"neighbor_columns":[j for j in range(m) if neighbors&(1<<j)],"deficiency":s.bit_count()-neighbors.bit_count()}}
        raise AssertionError("Hall witness missing")
    chosen=[]
    mask=0
    for i in range(n):
        for j in range(m): # lexicographic tie-break in row order
            edge=1<<j
            if mask&edge or costs[i][j] is None: continue
            tail=best(mask|edge)
            if tail is not None and costs[i][j]+tail==best(mask):
                chosen.append(j);mask|=edge;break
        else: raise AssertionError("reconstruction failed")
    return {"status":"optimal","cost":optimum,"columns":chosen}
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES: invalid()
        req=json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=lambda _:invalid())
        print(json.dumps(solve(req),separators=(",",":")))
        return 0
    except (ValueError,TypeError,RecursionError,UnicodeError):
        print('{"error":"invalid_request"}')
        return 2
if __name__=="__main__": sys.exit(main())
