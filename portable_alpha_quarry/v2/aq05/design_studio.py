"""Original bounded full-factorial complete-block design for ordinary experiments."""
import hashlib
import itertools
import json
import math
import re
import sys
from collections import Counter

MAX_BYTES=131072
MAX_TREATMENTS=512
MAX_RUNS=4096

def require(ok):
    if not ok:
        raise ValueError("invalid_request")

def fields(obj,names):
    require(isinstance(obj,dict) and set(obj)==set(names))

def label(x):
    require(isinstance(x,str) and 1<=len(x)<=40 and x==x.strip()
            and all(c.isprintable() for c in x))
    return x

def order_key(seed,block,tid):
    # A portable deterministic pseudorandom ordering, independent of random.shuffle.
    msg=f"AQ05-V2/design/{seed}/{block}/{tid}".encode("ascii")
    return hashlib.sha256(msg).digest(),tid

def design(req):
    fields(req,("factors","blocks","seed"))
    factors=req["factors"]
    require(isinstance(factors,list) and 1<=len(factors)<=8)
    names,levels=[],[]
    for f in factors:
        fields(f,("name","levels"))
        n=f["name"]
        require(isinstance(n,str) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,31}",n) is not None and n not in names)
        lv=f["levels"]
        require(isinstance(lv,list) and 2<=len(lv)<=8)
        lv=[label(v) for v in lv]
        require(len(set(lv))==len(lv))
        names.append(n);levels.append(lv)
    blocks,seed=req["blocks"],req["seed"]
    require(type(blocks) is int and 1<=blocks<=20
            and type(seed) is int and 0<=seed<=2**64-1)
    count=math.prod(map(len,levels))
    require(count<=MAX_TREATMENTS and blocks*count<=MAX_RUNS)
    treatments=[{"id":i+1,"levels":dict(zip(names,values))}
                for i,values in enumerate(itertools.product(*levels))]
    runs=[]
    for block in range(1,blocks+1):
        ordered=sorted(treatments,key=lambda t:order_key(seed,block,t["id"]))
        for i,t in enumerate(ordered,1):
            runs.append({"block":block,"position":i,"treatment_id":t["id"],"levels":t["levels"]})
    by_block=[]
    for b in range(1,blocks+1):
        rows=[r for r in runs if r["block"]==b]
        counts=Counter(r["treatment_id"] for r in rows)
        margins=[]
        for name,ls in zip(names,levels):
            obs=Counter(r["levels"][name] for r in rows)
            margins.append({"factor":name,"expected_per_level":count//len(ls),
                            "counts":[{"level":v,"count":obs[v]} for v in ls],
                            "balanced":all(obs[v]==count//len(ls) for v in ls)})
        by_block.append({"block":b,"distinct_treatments":len(counts),
                         "missing_treatments":count-len(counts),
                         "repeat_runs":sum(v-1 for v in counts.values()),
                         "complete":set(counts)==set(range(1,count+1)) and all(v==1 for v in counts.values()),
                         "margins":margins})
    return {"method":"full_factorial_complete_blocks_sha256_order",
            "seed":seed,"treatments":treatments,"runs":runs,
            "diagnostics":{"treatment_count":count,"block_count":blocks,
            "run_count":len(runs),"all_blocks_complete":all(b["complete"] for b in by_block),
            "all_margins_balanced":all(m["balanced"] for b in by_block for m in b["margins"]),
            "blocks":by_block}}

def unique(pairs):
    obj={}
    for k,v in pairs:
        require(k not in obj)
        obj[k]=v
    return obj

def constant(_):
    raise ValueError("invalid_request")

def main():
    try:
        raw=sys.stdin.buffer.read(MAX_BYTES+1)
        require(len(raw)<=MAX_BYTES)
        obj=json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=constant)
        print(json.dumps(design(obj),ensure_ascii=True,allow_nan=False,separators=(",",":")))
        return 0
    except (ValueError,TypeError,OverflowError,RecursionError):
        print('{"error":"invalid_request"}')
        return 2

if __name__=="__main__":
    sys.exit(main())
