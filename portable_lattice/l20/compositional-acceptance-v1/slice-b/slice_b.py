"""Fixed typed crosswalk/FK/three-way merge composition. Offline preview only."""
import json,sys,hashlib,math
from pathlib import Path
from collections import Counter,defaultdict
ROOT=Path(__file__).resolve().parents[4]
HERE=Path(__file__).resolve().parent
PINS={'portable_lattice/l02/multiset_delta.py': 'b63a26f8160254dd55408d6fcf61610be94532687bedf1f7d99405d670a4c347', 'portable_lattice/l02/replay/replay_delta.py': '7ba84d274e495285121575a397f5137c80841712eb1656b43b7dc6506e162c61', 'portable_lattice/l02/three-way/three_way.py': '5ba267cd9dd8b57d6ad0eb02c67c00852a2e04ece7ea297114e2301f006409d6', 'portable_lattice/l07/foreign_key_audit.py': '38e610a730148306577e502015fc400eda5f2a4f2f3d9e866e4a22c81e3fbc17', 'portable_lattice/l08/crosswalk.py': 'c59e0b6c08d0a091e56973577ba83f6c73815799a64ab385aa1d91d557259bee'}
def verify():
    for n,h in PINS.items():
        if hashlib.sha256((ROOT/n).read_bytes()).hexdigest()!=h:
            raise ValueError("DEPENDENCY_MISMATCH")
try:
    verify()
except (ValueError,OSError):
    print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr)
    raise SystemExit(2)
sys.path.insert(0,str(ROOT))
from portable_lattice.l08 import crosswalk
from portable_lattice.l07 import foreign_key_audit
from portable_lattice.l02 import multiset_delta
# Fixed literal path; directory name is not an importable identifier.
sys.path.insert(0,str(ROOT/"portable_lattice/l02/three-way"))
import three_way
MAX_INPUT=512*1024
MAX_OUTPUT=4*1024*1024
SIDES=("base","left","right")
PRIOR={"pr":150,"commit":"13d247a8d58dbd1e09e4e170fabd7dd36b1cf2f9","sha256":"a1e7309d42d8beb690c755686726a80534b0ecbc96e1bdeb631267b23cea4e78","fixture_sha256":"0ca632ec760482e997a0168d6167f9fd8a88dc374c1e38d5924bec9a06eb314e","families":6,"executed_here":False}
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False)
def digest(v):return hashlib.sha256(canon(v).encode()).hexdigest()
def fail(code="INVALID_INPUT"):raise ValueError(code)
def scalar(v,category=False):
    if type(v) not in (str,bool,int,float,type(None)):fail()
    if category and (v is None or (type(v) is float and v==0 and math.copysign(1,v)<0)):fail()
    if type(v) is int and abs(v)>2**53-1:fail()
    if type(v) is float and not math.isfinite(v):fail()
    if type(v) is str and len(v.encode("utf-8"))>(512 if category else 4096):fail()
    return canon(v)
def receipt(stage,source,output):return dict(stage=stage,input_sha256=digest(source),output_sha256=digest(output),receipt=output)
def mapping(s):
    for v in s["source_vocab"]+s["target_vocab"]:scalar(v,True)
    for e in s["edges"]:scalar(e["source"],True);scalar(e["target"],True)
    a=crosswalk.audit(s)
    if not a["valid"] or s["cardinality"]!="one_to_one":fail("CROSSWALK_GATE")
    m={scalar(e["source"],True):e["target"] for e in s["edges"] if e["version"]==s["selected_version"]}
    if len(m)!=len(s["source_vocab"]) or len({scalar(x,True) for x in m.values()})!=len(s["target_vocab"]):fail("CROSSWALK_GATE")
    return a,m
def projection(rows,m):
    if type(rows) is not list or len(rows)>1000:fail()
    out=[]
    for r in rows:
        if type(r) is not dict or len(r)>64 or "id" not in r or r["id"] is None or "category" not in r:fail()
        for k,v in r.items():
            if len(k.encode())>128:fail()
            scalar(v,k=="category")
        k=scalar(r["category"],True)
        if k not in m:fail("UNKNOWN_SOURCE_CATEGORY")
        out.append(dict(r,category=m[k]))
    return out
def grouped(rows):
    g=defaultdict(Counter)
    for r in rows:g[canon([r["id"]])][canon(r)]+=1
    return g
def tokens(c):return [json.loads(t) for t in sorted(c) for _ in range(c[t])]
def independent_check(projected,p):
    b,l,r=(grouped(projected[s]) for s in SIDES)
    empty=Counter(); counts=Counter();merged=Counter();groups={}
    for k in set(b)|set(l)|set(r):
        a,x,y=(g.get(k,empty) for g in (b,l,r))
        if a==x==y:status="unchanged";chosen=a
        elif x==y:status="same_change";chosen=x
        elif a==x:status="right_only";chosen=y
        elif a==y:status="left_only";chosen=x
        else:status="conflict";chosen=None
        counts[status]+=1
        if chosen is not None:merged.update(chosen)
        groups[digest(json.loads(k))]=(status,{s:sum(c.values()) for s,c in zip(SIDES,(a,x,y))},{s:digest(tokens(c)) for s,c in zip(SIDES,(a,x,y))},None if chosen is None else sum(chosen.values()),None if chosen is None else digest(tokens(chosen)))
    if dict(p["group_counts"])!={s:counts[s] for s in ("unchanged","same_change","left_only","right_only","conflict")}:fail("INVARIANT_FAILURE")
    actual={g["key_sha256"]:(g["status"],g["counts"],g["row_multiset_sha256"],g["selected_count"],g["selected_multiset_sha256"]) for g in p["groups"]}
    if actual!=groups or len(actual)!=len(p["groups"]):fail("INVARIANT_FAILURE")
    for side in ("left","right"):
        q=p["branch_verification"]["base_to_"+side]
        if not q["inverse_verified"] or q["counts"]!={"original":len(projected["base"]),"target":len(projected[side]),"inverse":len(projected["base"])}:fail("INVARIANT_FAILURE")
    if counts["conflict"]:
        if p["merge_available"] or p["merged_rows"] is not None or p["merged_verification"] is not None:fail("INVARIANT_FAILURE")
    else:
        if not p["merge_available"] or canon(p["merged_rows"])!=canon(tokens(merged)):fail("INVARIANT_FAILURE")
        for s in SIDES:
            q=p["merged_verification"][s+"_to_merged"]
            if not q["inverse_verified"] or q["counts"]!={"original":len(projected[s]),"target":sum(merged.values()),"inverse":len(projected[s])}:fail("INVARIANT_FAILURE")
def run(req):
    if type(req) is not dict or set(req)!={"crosswalks","parents",*SIDES} or set(req["crosswalks"])!=set(SIDES):fail()
    stages=[]; maps={};projected={}
    for side in SIDES:
        s=req["crosswalks"][side];a,m=mapping(s);maps[side]=m;stages.append(receipt("L08-"+side,s,a))
    if any(canon(maps[s])!=canon(maps["base"]) or req["crosswalks"][s]["selected_version"]!=req["crosswalks"]["base"]["selected_version"] for s in SIDES):fail("MAPPING_CHANGED")
    parents=req["parents"]
    if type(parents) is not list or any(type(p) is not dict or set(p)!={"category"} for p in parents):fail("RELATIONAL_GATE")
    domain=[scalar(p["category"],True) for p in parents]
    expected={scalar(v,True) for v in maps["base"].values()}
    for side in SIDES:
        rows=req[side];p=projection(rows,maps[side]);projected[side]=p
        if len(p)!=len(rows) or any(canon({k:v for k,v in a.items() if k!="category"})!=canon({k:v for k,v in b.items() if k!="category"}) for a,b in zip(rows,p)):fail("INVARIANT_FAILURE")
        stages.append(receipt("typed-projection-"+side,rows,p))
        fk=foreign_key_audit.audit(parents,p,["category"],["category"])
        if set(domain)!=expected or len(domain)!=len(expected) or fk["counts"]["parents"]["unique"]!=len(parents) or fk["counts"]["children"]["valid"]!=len(p):fail("RELATIONAL_GATE")
        if any(c["status"]!="valid" or scalar(parents[c["parent_index"]]["category"],True)!=scalar(p[c["index"]]["category"],True) for c in fk["children"]):fail("INVARIANT_FAILURE")
        stages.append(receipt("L07-"+side,{"parents":parents,"children":p},fk))
    preview=three_way.preview(projected["base"],projected["left"],projected["right"],["id"])
    independent_check(projected,preview)
    stages.append(receipt("L02-three-way",projected,preview))
    if preview["merge_available"]:
        mfk=foreign_key_audit.audit(parents,preview["merged_rows"],["category"],["category"])
        if mfk["counts"]["children"]["valid"]!=len(preview["merged_rows"]):fail("INVARIANT_FAILURE")
        stages.append(receipt("L07-merged",{"parents":parents,"children":preview["merged_rows"]},mfk))
    output=dict(schema="pocket-lattice-l20-v3-b-v1",status="MERGE_PREVIEW_AVAILABLE" if preview["merge_available"] else "CONFLICT_WITHHELD",family_count=3,families=["L08","L07","L02"],prior_external=PRIOR,input_sha256=digest(req),dependency_sha256=PINS,selected_version=req["crosswalks"]["base"]["selected_version"],stages=stages,preview=preview)
    if len(canon(output).encode())>MAX_OUTPUT:fail()
    return output
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT+1)
        if len(raw)>MAX_INPUT:fail()
        req=json.loads(raw.decode("utf-8"),object_pairs_hook=multiset_delta._object,parse_int=multiset_delta._integer,parse_float=multiset_delta._real,parse_constant=multiset_delta._constant)
        output=run(req)
    except (ValueError,UnicodeError,TypeError,KeyError,IndexError,AttributeError,RecursionError,OverflowError) as e:
        codes={"CROSSWALK_GATE","MAPPING_CHANGED","RELATIONAL_GATE","UNKNOWN_SOURCE_CATEGORY","INVARIANT_FAILURE"}
        print(canon({"error":str(e) if str(e) in codes else "INVALID_INPUT"}),file=sys.stderr);return 2
    print(canon(output));return 0
if __name__=="__main__":raise SystemExit(main())
