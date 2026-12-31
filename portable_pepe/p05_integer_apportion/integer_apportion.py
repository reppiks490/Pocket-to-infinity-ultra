"""Exact largest-remainder allocation of indivisible units; input-order ties."""
import json,sys
def apportion(a):
    if type(a) is not dict or set(a)!={"units","weights"}:raise ValueError()
    total,w=a["units"],a["weights"]
    if type(total) is not int or not 0<=total<=10**9 or type(w) is not list or not 1<=len(w)<=128 or any(type(x) is not int or not 0<=x<=10**9 for x in w):raise ValueError()
    den=sum(w)
    if den==0:raise ValueError()
    pairs=[divmod(total*x,den) for x in w];base=[q for q,r in pairs]
    left=total-sum(base);order=sorted(range(len(w)),key=lambda i:(-pairs[i][1],i))
    for i in order[:left]:base[i]+=1
    return {"allocations":base,"total_units":total,"weight_sum":den,"method":"largest_remainder","tie_break":"input_order"}
def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError()
        d[k]=v
    return d
def main():
    try:
        raw=sys.stdin.buffer.read(1048577)
        if len(raw)>1048576:raise ValueError()
        print(json.dumps(apportion(json.loads(raw.decode("utf-8","strict"),object_pairs_hook=unique)),separators=(",",":")))
    except (ValueError,TypeError,UnicodeError,RecursionError,OverflowError):return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
