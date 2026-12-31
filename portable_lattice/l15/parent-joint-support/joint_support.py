"""Fixed higher-order parent support; only supplied observed eligible parents."""
from __future__ import annotations
import hashlib,json,math,os,subprocess,sys,tempfile
from fractions import Fraction
from pathlib import Path

MAX_INPUT=1_048_576
MAX_OUTPUT=4*1024*1024
MAX_CHILDREN=8
PATH_ROOT=Path(__file__).resolve().parent.parent
PINS=(("nested_shape.py",7604,"04ce1ba4d5ec6043aa5c82aa81e2fced4d2171c93873438e58ebe828b9dd125d"),
      ("parent-context/parent_context.py",14677,"d518f6da7a4e205b5fd39d5d564f6b943eebb196eed678002536d5a94a77dae4"))
MODES=("present","nonnull","conform")
class Refused(ValueError):pass
class PinError(ValueError):pass
def need(ok):
    if not ok:raise Refused("invalid_parent_joint_support")
def canon(x):return json.dumps(x,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode("ascii")
def sha(x):return hashlib.sha256(x).hexdigest()
def pairs(p):
    x={}
    for k,v in p:
        need(k not in x);x[k]=v
    return x
def integer(s):
    need(len(s)<=17)
    n=int(s);need(abs(n)<=(1<<53)-1);return n
def real(s):
    need(len(s)<=512)
    n=float(s);need(math.isfinite(n));return n
def const(_):raise Refused("invalid_parent_joint_support")
def load(raw):
    need(type(raw) is bytes and len(raw)<=MAX_INPUT)
    return json.loads(raw.decode("utf-8","strict"),object_pairs_hook=pairs,parse_int=integer,parse_float=real,parse_constant=const)
def exact_file(rel,size,digest):
    try:
        with (PATH_ROOT/rel).open("rb") as f:b=f.read(size+1)
    except OSError:raise PinError("pinned_dependency_mismatch") from None
    if len(b)!=size or sha(b)!=digest:raise PinError("pinned_dependency_mismatch")
    return b
def run_context(request):
    # Stage only reviewed in-memory bytes to a fresh private directory.
    source=[(rel,exact_file(rel,n,d)) for rel,n,d in PINS]
    with tempfile.TemporaryDirectory(prefix="l15-joint-") as tmp:
        root=Path(tmp)
        for rel,data in source:
            path=root/rel;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
        p=subprocess.run([sys.executable,"-I","-B",str(root/"parent-context/parent_context.py")],
                         input=canon(dict(request,parent_kind="object",parent_cardinality=None,co_occurrence=None)),
                         capture_output=True,cwd=tmp,env={"PATH":os.defpath,"LC_ALL":"C","TZ":"UTC"},timeout=30)
    need(p.returncode==0 and not p.stderr and len(p.stdout)<=MAX_OUTPUT)
    return json.loads(p.stdout),sha(p.stdout)
def enumerate_parents(v,path,i=0):
    if i==len(path):
        if type(v) is dict:yield v
        return
    s=path[i]
    if "key" in s:
        if type(v) is dict and s["key"] in v:yield from enumerate_parents(v[s["key"]],path,i+1)
    elif type(v) is list:
        if "index" in s:
            j=s["index"]
            if j<len(v):yield from enumerate_parents(v[j],path,i+1)
        else:
            for item in v:yield from enumerate_parents(item,path,i+1)
def masks(parent,contracts):
    out={k:0 for k in MODES}
    types={"boolean":bool,"integer":int,"real":float,"string":str,"array":list,"object":dict}
    for i,c in enumerate(contracts):
        bit=1<<i;k=c["key"]
        if k not in parent:ok=not c["required"]
        else:
            out["present"]|=bit;v=parent[k]
            if v is None:ok=c["nullable"]
            else:
                out["nonnull"]|=bit;ok=type(v) is types[c["allowed_kind"]]
                card=c["cardinality"]
                if ok and card is not None:ok=card["min"]<=len(v)<=card["max"]
        if ok:out["conform"]|=bit
    return out
def collect(docs,path,contracts,old):
    size=1<<len(contracts)
    ps={m:[0]*size for m in MODES};ds={m:[0]*size for m in MODES}
    eligible=0;eligible_docs=0
    for doc in docs:
        found={m:set() for m in MODES};n=0
        for parent in enumerate_parents(doc,path):
            n+=1;eligible+=1
            bits=masks(parent,contracts)
            for mode,mask in bits.items():
                sub=mask
                while sub:
                    ps[mode][sub]+=1;found[mode].add(sub);sub=(sub-1)&mask
        eligible_docs+=bool(n)
        for mode,subsets in found.items():
            for sub in subsets:ds[mode][sub]+=1
    counts=old["counts"]
    # Pinned independent L15-A validates all branches and conservative caps.
    if not (eligible==counts["eligible_parent_occurrences"] and eligible_docs==counts["documents_with_eligible_parent"] and len(docs)==counts["documents"]):
        raise RuntimeError("parent support denominator mismatch")
    children={c["key"]:c for c in old["children"]}
    for i,c in enumerate(contracts):
        x=children[c["key"]];m=1<<i
        if (ps["present"][m],ps["nonnull"][m],ps["conform"][m])!=(x["null"]+x["nonnull"],x["nonnull"],x["conforming"]):
            raise RuntimeError("parent support singleton mismatch")
    for m in MODES:
        ps[m][0]=eligible;ds[m][0]=eligible_docs
        for s in range(1,size):
            if not (0<=ds[m][s]<=min(eligible_docs,ps[m][s]) and 0<=ps[m][s]<=eligible):raise RuntimeError("support bound")
            for i in range(len(contracts)):
                if s&(1<<i):
                    child=s^(1<<i)
                    if ps[m][s]>ps[m][child] or ds[m][s]>ds[m][child]:raise RuntimeError("support monotonicity")
    return {"eligible_parents":eligible,"documents":len(docs),"documents_with_eligible_parent":eligible_docs},ps,ds
def ratio(n,d):return {"numerator":n,"denominator":d} if d else None
def difference(a,b):
    if a is None or b is None:return None
    r=Fraction(a["numerator"],a["denominator"])-Fraction(b["numerator"],b["denominator"])
    return ratio(r.numerator,r.denominator)
def point(d,p,c):
    return {"parents":p,"documents":c,"parent_fraction":ratio(p,d["eligible_parents"]),
            "document_fraction":ratio(c,d["documents"]),"eligible_document_fraction":ratio(c,d["documents_with_eligible_parent"])}
def delta(b,a):
    return {k:a[k]-b[k] if k in {"parents","documents"} else difference(a[k],b[k]) for k in b}
def audit(request):
    need(type(request) is dict and set(request)=={"before","after","parent_path","child_contracts"})
    need(len(canon(request))<=MAX_INPUT)
    raw=request["child_contracts"]
    need(type(raw) is list and 1<=len(raw)<=MAX_CHILDREN)
    context,context_sha=run_context(request)
    contracts=context["child_contracts"];keys=[c["key"] for c in contracts]
    sides={side:collect(request[side],request["parent_path"],contracts,context[side]) for side in ("before","after")}
    size=1<<len(keys)
    def labels(mask):return [key for i,key in enumerate(keys) if mask&(1<<i)]
    order=sorted(range(1,size),key=lambda s:(s.bit_count(),labels(s)))
    subsets=[]
    for s in order:
        row={"keys":labels(s)}
        for m in MODES:
            b,a=(point(d,p[m][s],c[m][s]) for d,p,c in (sides["before"],sides["after"]))
            row[m]={"before":b,"after":a,"delta":delta(b,a)}
        subsets.append(row)
    frontier={}
    for side,(d,p,c) in sides.items():
        frontier[side]={}
        for m in MODES:
            if not d["eligible_parents"]:
                frontier[side][m]=None;continue
            witnesses=[]
            for s in order:
                proper=[s^(1<<i) for i in range(len(keys)) if s&(1<<i)]
                if p[m][s]==0 and all(p[m][q]>0 for q in proper):
                    witnesses.append({"keys":labels(s),"parents":0,"documents":0,"immediate_proper_subsets":[
                        {"keys":labels(q),"parents":p[m][q],"documents":c[m][q]} for q in sorted(proper,key=labels)]})
            frontier[side][m]=witnesses
    result={"schema":"pocket.lattice.l15.parent_joint_support.v1","parent_path":context["parent_path"],
            "child_contracts":contracts,"denominators":{s:d[0] for s,d in sides.items()},
            "subsets":subsets,"frontier":frontier,"parent_context_stdout_sha256":context_sha,
            "root_shape_sha256":context["root_shape_sha256"],"canonical_request_sha256":sha(canon(request)),
            "scope":"supplied eligible parent occurrences, not imputed or source-complete",
            "frontier_definition":"inclusion-minimal zero observed joint support with positive immediate proper-subset support; empty subset is eligible-parent baseline",
            "source_completeness_verified":False,"array_identity_inferred":False,"schema_inferred":False}
    need(len(canon(result))+1<=MAX_OUTPUT)
    return result
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT+1)
        result=canon(audit(load(raw)))+b"\n"
    except PinError:
        print('{"error":"pinned_dependency_mismatch"}',file=sys.stderr);return 2
    except (ValueError,TypeError,RecursionError,OverflowError,KeyError,subprocess.TimeoutExpired):
        print('{"error":"invalid_parent_joint_support"}',file=sys.stderr);return 2
    sys.stdout.buffer.write(result);return 0
if __name__=="__main__":raise SystemExit(main())
