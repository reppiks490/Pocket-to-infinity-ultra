"""Deterministic cyclic Latin squares for ordinary experiments; no inference."""
import argparse
import csv
import hashlib
import io
import json
import sys
from collections import Counter

MAX_BYTES=65536
MAX_N=32

def require(ok):
    if not ok:raise ValueError("invalid_request")

def unique(pairs):
    obj={}
    for k,v in pairs:
        require(k not in obj);obj[k]=v
    return obj

def reject_constant(_):
    raise ValueError("invalid_request")

def label(value):
    require(isinstance(value,str) and 1<=len(value)<=60 and value==value.strip()
            and all(c.isprintable() for c in value) and value[0] not in "=+-@")
    return value

def permutation(n,seed,axis):
    if seed is None:return list(range(n))
    return sorted(range(n),key=lambda i:(hashlib.sha256(f"AQ05-LATIN/{seed}/{axis}/{i}".encode("ascii")).digest(),i))

def design(req):
    require(isinstance(req,dict) and set(req) in ({"treatments"},{"treatments","seed"}))
    names=req["treatments"]
    require(isinstance(names,list) and 2<=len(names)<=MAX_N)
    names=[label(v) for v in names];n=len(names)
    require(len(set(names))==n)
    seed=req.get("seed")
    if "seed" in req:require(type(seed) is int and 0<=seed<=2**64-1)
    rp=permutation(n,seed,"row");cp=permutation(n,seed,"column");tp=permutation(n,seed,"treatment")
    rids=[f"R{i+1:02d}" for i in range(n)]
    cids=[f"C{i+1:02d}" for i in range(n)]
    tids=[f"T{i+1:02d}" for i in range(n)]
    schedule=[]
    for ri,r in enumerate(rp,1):
        for ci,c in enumerate(cp,1):
            t=tp[(r+c)%n]
            schedule.append({"row_position":ri,"column_position":ci,"row_id":rids[r],
                             "column_id":cids[c],"treatment_id":tids[t],"treatment_label":names[t]})
    def group(axis,keys):
        result=[]
        for k in keys:
            obs=Counter(x["treatment_id"] for x in schedule if x[axis]==k)
            result.append({"id":k,"counts":[obs[t] for t in tids],
                           "balanced":all(obs[t]==1 for t in tids)})
        return result
    rows=group("row_id",rids);cols=group("column_id",cids)
    totals=Counter(x["treatment_id"] for x in schedule)
    return {"method":"cyclic_latin_square" if seed is None else "cyclic_latin_square_seeded_permutations",
            "seed":seed,"order":n,"row_order":[rids[r] for r in rp],
            "column_order":[cids[c] for c in cp],
            "treatments":[{"id":k,"label":v} for k,v in zip(tids,names)],
            "schedule":schedule,"diagnostics":{"row_treatment_counts":rows,
            "column_treatment_counts":cols,"treatment_totals":[{"id":t,"count":totals[t]} for t in tids],
            "all_rows_balanced":all(r["balanced"] for r in rows),
            "all_columns_balanced":all(c["balanced"] for c in cols),
            "all_treatment_totals_balanced":all(totals[t]==n for t in tids)}}

def render_csv(result):
    out=io.StringIO(newline="")
    writer=csv.DictWriter(out,fieldnames=list(result["schedule"][0]),lineterminator="\r\n")
    writer.writeheader();writer.writerows(result["schedule"])
    return out.getvalue()

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv",action="store_true")
    args=parser.parse_args()
    try:
        raw=sys.stdin.buffer.read(MAX_BYTES+1);require(len(raw)<=MAX_BYTES)
        req=json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=reject_constant)
        result=design(req)
        if args.csv:sys.stdout.buffer.write(render_csv(result).encode("utf-8"))
        else:print(json.dumps(result,ensure_ascii=True,allow_nan=False))
        return 0
    except (ValueError,TypeError,OverflowError,RecursionError):
        print('{"error":"invalid_request"}',file=sys.stderr);return 2
if __name__=="__main__":sys.exit(main())
