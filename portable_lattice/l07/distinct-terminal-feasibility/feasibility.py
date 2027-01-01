"""Count-only hypothetical all-distinct terminal feasibility from exact F."""
import hashlib,json,math,os,re,subprocess,sys,tempfile
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[3]
MAX_INPUT=1048576+1024
MAX_OUTPUT=1048576
PINS=(
 ('portable_lattice/l07/ambiguity-explanation/ambiguity_explanation.py',11784,'d70307b9cc056630f7afb2a36a44b32c8ce8033e9b81b46451f2fa7ea29e85da'),
 ('portable_lattice/l07/candidate-delta/candidate_delta.py',7052,'4d487bd43f97730f8c8897f782d61a948512691d6f27b32da0d5e2f3436bf6e9'),
 ('portable_lattice/l07/candidate-overlap/overlap.py',6698,'d8f47ce9f057f16ce54486c3c345c96aeb09e57b89c98ee9ae825237527c9115'),
 ('portable_lattice/l07/chain-impact/chain_impact.py',7117,'07eb97729b050832c32677e13e8b6a6aac6b406530908b456ceb2811119dd3f4'),
 ('portable_lattice/l07/foreign_key_audit.py',5004,'38e610a730148306577e502015fc400eda5f2a4f2f3d9e866e4a22c81e3fbc17'),
 ('portable_lattice/l07/group-candidate-support/group.py',7995,'35f9efbed7b3bbb9cf4cd6321ae7749f356e3c4fc20f6c19c168ec930666fe99'),
 ('portable_lattice/l07/typed-chain/typed_chain.py',5222,'5a426c804f5c880bb1639dd5dc4667d3ddfb4229676ce3d33a21a14fadc4ecc9'),
)
ENTRY="portable_lattice/l07/group-candidate-support/group.py"
class Refused(ValueError):pass
class PinError(ValueError):pass
def require(x):
    if not x:raise Refused("INVALID_DISTINCT_TERMINAL_FEASIBILITY")
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(pairs):
    out={}
    for k,v in pairs:require(k not in out);out[k]=v
    return out
def integer(s):
    require(len(s)<=17);return int(s)
def real(s):
    f=float(s);require(math.isfinite(f));return f
def constant(_):raise Refused("INVALID_DISTINCT_TERMINAL_FEASIBILITY")
def pin_sources():
    buffers=[]
    for rel,n,d in PINS:
        try:
            with (ROOT/rel).open("rb") as f:b=f.read(n+1)
        except OSError:raise PinError("DEPENDENCY_MISMATCH") from None
        if len(b)!=n or sha(b)!=d:raise PinError("DEPENDENCY_MISMATCH")
        buffers.append((rel,b))
    return buffers
def produce(req,pin):
    files=pin_sources()
    with tempfile.TemporaryDirectory(prefix="l07-distinct-terminal-") as tmp:
        root=Path(tmp)
        for rel,b in files:
            dst=root/rel;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(b)
        p=subprocess.run([sys.executable,"-I","-B",str(root/ENTRY)],input=canon(req),capture_output=True,
                         cwd=root,env={"PATH":os.defpath,"LC_ALL":"C","TZ":"UTC"},timeout=120)
    require(p.returncode==0 and not p.stderr and len(p.stdout)<=4*1048576+1 and sha(p.stdout)==pin)
    r=json.loads(p.stdout);require(canon(r)+b"\n"==p.stdout and r["input_sha256"]==sha(canon(req))
       and r["schema"]=="pocket.lattice.l07.group_candidate_support.v1")
    require(all(r[k] is False for k in ("actual_resolution_performed","actual_join_performed","actual_mutation_performed","identity_inferred","external_source_verified")))
    return r
def analyze(t,n):
    full=(1<<n)-1
    masks={}
    for v in t["occupied_masks"]:
        m,c=v["mask"],v["count"]
        require(type(m) is int and type(c) is int and 1<=m<=full and c>0 and m not in masks)
        masks[m]=c
    require(sum(masks.values())==t["union_count"] and t["union_count"]<=256)
    require(sum(m.bit_count()*c for m,c in masks.items())==sum(t["individual_counts"])<=8192)
    require(t["individual_counts"]==[sum(c for m,c in masks.items() if m&(1<<i)) for i in range(n)])
    require(t["inclusive_subsets"]==[dict(mask=s,shared_count=sum(c for m,c in masks.items() if m&s==s)) for s in range(1,full+1)])
    require(t["multiplicity_histogram"]=={str(k):sum(c for m,c in masks.items() if m.bit_count()==k) for k in range(1,n+1)})
    require(t["all_group_shared"]==masks.get(full,0))
    # Each mask bucket has c distinct terminal identities, all adjacent to
    # the same child subset. Assign a chosen subset of unused child axes to
    # distinct identities in that bucket in falling-factorial(c,k) ways.
    # DP state is EXACT covered child subset, no actual terminal IDs.
    dp={0:1}
    for mask,c in sorted(masks.items()):
        nxt=Counter()
        for seen,ways in dp.items():
            available=mask&~seen;sub=available
            while True:
                k=sub.bit_count()
                if k<=c:nxt[seen|sub]+=ways*math.prod(range(c-k+1,c+1))
                if not sub:break
                sub=(sub-1)&available
        dp=nxt
    require(dp[0]==1 and all(dp.get(1<<i,0)==t["individual_counts"][i] for i in range(n)))
    # Independently expand anonymous terminal multiplicity and update one
    # possible child axis per individual terminal, not grouped combinations.
    direct=[0]*(full+1);direct[0]=1
    for mask,c in sorted(masks.items()):
        for _ in range(c):
            nxt=direct[:]
            for s,w in enumerate(direct):
                if not w:continue
                for i in range(n):
                    bit=1<<i
                    if mask&bit and not s&bit:nxt[s|bit]+=w
            direct=nxt
    require(direct==[dp.get(s,0) for s in range(full+1)])
    unions={s:sum(c for m,c in masks.items() if m&s) for s in range(1,full+1)}
    deficits={s:s.bit_count()-c for s,c in unions.items() if c<s.bit_count()}
    minimal=[s for s in sorted(deficits) if not any(j!=s and j&s==j for j in deficits)]
    # Hall condition for each subset: enumerate sub-subsets explicitly.
    for s in range(1,full+1):
        require(bool(direct[s])==(not any(j&s==j for j in deficits)))
    full_count=direct[full];largest=max(s.bit_count() for s,k in enumerate(direct) if k)
    require(largest==n-max(deficits.values(),default=0))
    return dict(terminal_union_count=t["union_count"],hypothetical_full_distinct_feasible=bool(full_count),
      full_injective_count=full_count,maximum_simultaneously_distinct_children=largest,
      subset_counts=[dict(mask=s,injective_count=k) for s,k in enumerate(direct)],
      partial_cardinality_totals=[dict(child_count=k,injective_count=sum(v for s,v in enumerate(direct) if s.bit_count()==k)) for k in range(n+1)],
      minimal_deficient_subsets=[dict(mask=s,child_count=s.bit_count(),candidate_union_count=unions[s],deficit=deficits[s]) for s in minimal],
      maximum_hall_deficit=max(deficits.values(),default=0))
def audit(q):
    require(type(q) is dict and set(q)=={"group_request","f_stdout_sha256"} and len(canon(q))<=MAX_INPUT)
    req=q["group_request"];pin=q["f_stdout_sha256"]
    require(type(req) is dict and len(canon(req))<=1048576 and type(pin) is str and re.fullmatch("[0-9a-f]{64}",pin) is not None)
    f=produce(req,pin);group=f["group"];n=len(group)
    require(n in (3,4) and group==sorted(req["group"]) and f["pair_count"]==n*(n-1)//2)
    result=dict(schema="pocket.lattice.l07.distinct_terminal_feasibility.v1",request_sha256=sha(canon(q)),
       f_stdout_sha256=pin,group_order_sha256=sha(canon(group)),group_size=n,comparison=f["comparison"],snapshots=None,
       actual_resolution_performed=False,actual_join_performed=False,actual_mutation_performed=False,identity_inferred=False,
       external_source_verified=False)
    if f["comparison"]=="withheld":
        require(f["snapshots"] is None and f["withheld_reasons"]);result["withheld_child_count"]=len(f["withheld_reasons"]);return result
    require(f["comparison"]=="compared" and not f["withheld_reasons"])
    result["snapshots"]={}
    for side in ("before","after"):
        s=f["snapshots"][side];require(s["actual_terminal_status"]=="blocked_upstream_for_all_group_children")
        result["snapshots"][side]=dict(analyze(s["terminals"],n),actual_terminal_status=s["actual_terminal_status"])
    require(len(canon(result))+1<=MAX_OUTPUT)
    return result
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT+1);require(len(raw)<=MAX_INPUT)
        q=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=unique,parse_int=integer,parse_float=real,parse_constant=constant)
        out=canon(audit(q))+b"\n"
    except PinError:
        print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,IndexError,RecursionError,OverflowError,subprocess.TimeoutExpired):
        print('{"error":"INVALID_DISTINCT_TERMINAL_FEASIBILITY"}',file=sys.stderr);return 2
    sys.stdout.buffer.write(out);return 0
if __name__=="__main__":raise SystemExit(main())
