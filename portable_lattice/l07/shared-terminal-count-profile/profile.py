"""Count anonymous shared-terminal usage among hypothetical injective mappings."""
import hashlib,json,math,os,re,subprocess,sys,tempfile
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
MAX_INPUT=1048576+2048
MAX_OUTPUT=1048576
F='portable_lattice/l07/group-candidate-support/group.py'
G='portable_lattice/l07/distinct-terminal-feasibility/feasibility.py'
PINS=(
 ('portable_lattice/l07/ambiguity-explanation/ambiguity_explanation.py',11784,'d70307b9cc056630f7afb2a36a44b32c8ce8033e9b81b46451f2fa7ea29e85da'),
 ('portable_lattice/l07/candidate-delta/candidate_delta.py',7052,'4d487bd43f97730f8c8897f782d61a948512691d6f27b32da0d5e2f3436bf6e9'),
 ('portable_lattice/l07/candidate-overlap/overlap.py',6698,'d8f47ce9f057f16ce54486c3c345c96aeb09e57b89c98ee9ae825237527c9115'),
 ('portable_lattice/l07/chain-impact/chain_impact.py',7117,'07eb97729b050832c32677e13e8b6a6aac6b406530908b456ceb2811119dd3f4'),
 ('portable_lattice/l07/foreign_key_audit.py',5004,'38e610a730148306577e502015fc400eda5f2a4f2f3d9e866e4a22c81e3fbc17'),
 (F,7995,'35f9efbed7b3bbb9cf4cd6321ae7749f356e3c4fc20f6c19c168ec930666fe99'),
 (G,8522,'84aad0e58009bbd4f96463d387cab0f72c66eb7ebbdbb1a6c992c4bc2036cb10'),
 ('portable_lattice/l07/typed-chain/typed_chain.py',5222,'5a426c804f5c880bb1639dd5dc4667d3ddfb4229676ce3d33a21a14fadc4ecc9'),
)
class Refused(ValueError):pass
class PinError(ValueError):pass
def require(x):
    if not x:raise Refused("INVALID_SHARED_TERMINAL_PROFILE")
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(pairs):
    out={}
    for k,v in pairs:require(k not in out);out[k]=v
    return out
def integer(s):
    require(len(s)<=17);return int(s)
def real(s):
    x=float(s);require(math.isfinite(x));return x
def constant(_):raise Refused("INVALID_SHARED_TERMINAL_PROFILE")
def digest(s):return type(s) is str and re.fullmatch("[0-9a-f]{64}",s) is not None
def pin_sources():
    out=[]
    for rel,n,h in PINS:
        try:
            with (ROOT/rel).open("rb") as f:b=f.read(n+1)
        except OSError:raise PinError("DEPENDENCY_MISMATCH") from None
        if len(b)!=n or sha(b)!=h:raise PinError("DEPENDENCY_MISMATCH")
        out.append((rel,b))
    return out
def produce(g_request,g_pin):
    # Both exact CLIs use the same verified held buffers. No dynamic
    # selection of a source or invocation based on caller text.
    files=pin_sources()
    with tempfile.TemporaryDirectory(prefix="l07-shared-terminal-") as tmp:
        root=Path(tmp)
        for rel,b in files:
            dst=root/rel;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(b)
        def fixed(path,req,pin):
            p=subprocess.run([sys.executable,"-I","-B",str(root/path)],input=canon(req),capture_output=True,
                cwd=root,env={"PATH":os.defpath,"LC_ALL":"C","TZ":"UTC"},timeout=150)
            require(p.returncode==0 and not p.stderr and len(p.stdout)<=4*1048576+1 and sha(p.stdout)==pin)
            r=json.loads(p.stdout);require(canon(r)+b"\n"==p.stdout)
            require(all(r[k] is False for k in ("actual_resolution_performed","actual_join_performed","actual_mutation_performed","identity_inferred","external_source_verified")))
            return r
        g=fixed(G,g_request,g_pin)
        f=fixed(F,g_request["group_request"],g_request["f_stdout_sha256"])
    require(g["schema"]=="pocket.lattice.l07.distinct_terminal_feasibility.v1" and f["schema"]=="pocket.lattice.l07.group_candidate_support.v1")
    require(g["request_sha256"]==sha(canon(g_request)) and f["input_sha256"]==sha(canon(g_request["group_request"])))
    require(g["f_stdout_sha256"]==g_request["f_stdout_sha256"] and g["group_order_sha256"]==sha(canon(f["group"])))
    require(g["group_size"]==len(f["group"]) and g["comparison"]==f["comparison"])
    return g,f
def analyze(t,g,n,lo,hi):
    full=(1<<n)-1
    masks={}
    for row in t["occupied_masks"]:
        m,c=row["mask"],row["count"]
        require(type(m) is int and type(c) is int and 1<=m<=full and c>0 and m not in masks)
        masks[m]=c
    require(sum(masks.values())==t["union_count"]==g["terminal_union_count"]<=256)
    require(t["individual_counts"]==[sum(c for m,c in masks.items() if m&(1<<i)) for i in range(n)])
    # A terminal is shared if its FULL nominated group mask has >=2 bits.
    # Axis subset restriction never changes the terminal's category.
    dp={(0,0):1}
    for m,c in sorted(masks.items()):
        nxt=Counter()
        shared=(m.bit_count()>1)
        for (seen,j),ways in dp.items():
            a=m&~seen;s=a
            while True:
                k=s.bit_count()
                if k<=c:nxt[seen|s,j+k*shared]+=ways*math.prod(range(c-k+1,c+1))
                if s==0:break
                s=(s-1)&a
        dp=nxt
    # Independent expanded anonymous terminal counting, one terminal
    # at a time, at most one child axis per terminal.
    direct={(0,0):1}
    for m,c in sorted(masks.items()):
        for _ in range(c):
            nxt=Counter(direct)
            for (seen,j),ways in direct.items():
                for i in range(n):
                    bit=1<<i
                    if m&bit and not seen&bit:nxt[seen|bit,j+(m.bit_count()>1)]+=ways
            direct=nxt
    require(dict(direct)==dict(dp))
    rows=[];totals=[]
    for s in range(full+1):
        hist=[direct.get((s,k),0) for k in range(s.bit_count()+1)]
        count=sum(hist);allowed=sum(hist[lo:hi+1])
        rows.append(dict(mask=s,child_count=s.bit_count(),shared_count_profile=hist,total=count,allowed=allowed,outside=count-allowed))
        totals.append(dict(mask=s,injective_count=count))
    require(totals==g["subset_counts"])
    require(sum(rows[-1]["shared_count_profile"])==g["full_injective_count"])
    return dict(terminal_union_count=t["union_count"],shared_terminal_count=sum(c for m,c in masks.items() if m.bit_count()>1),
        exclusive_terminal_count=sum(c for m,c in masks.items() if m.bit_count()==1),
        subset_profiles=rows,full_shared_count_profile=rows[-1]["shared_count_profile"],
        full_total=rows[-1]["total"],full_allowed=rows[-1]["allowed"],full_outside=rows[-1]["outside"],
        full_allowed_feasible=bool(rows[-1]["allowed"]),actual_terminal_status=g["actual_terminal_status"])
def audit(q):
    require(type(q) is dict and set(q)=={"feasibility_request","g_stdout_sha256","minimum_shared","maximum_shared"} and len(canon(q))<=MAX_INPUT)
    req=q["feasibility_request"];pin=q["g_stdout_sha256"];lo=q["minimum_shared"];hi=q["maximum_shared"]
    require(type(req) is dict and set(req)=={"group_request","f_stdout_sha256"} and len(canon(req))<=1048576+1024 and digest(pin) and digest(req["f_stdout_sha256"]))
    require(type(req["group_request"]) is dict and type(req["group_request"].get("group")) is list)
    n=len(req["group_request"]["group"])
    require(n in (3,4) and type(lo) is int and type(hi) is int and 0<=lo<=hi<=n)
    g,f=produce(req,pin)
    require(g["group_size"]==n)
    r=dict(schema="pocket.lattice.l07.shared_terminal_count_profile.v1",request_sha256=sha(canon(q)),
        g_stdout_sha256=pin,f_stdout_sha256=req["f_stdout_sha256"],group_order_sha256=g["group_order_sha256"],
        group_size=n,minimum_shared=lo,maximum_shared=hi,comparison=g["comparison"],snapshots=None,
        actual_resolution_performed=False,actual_join_performed=False,actual_mutation_performed=False,identity_inferred=False,
        external_source_verified=False,actual_assignment_selected=False,scope="Hypothetical count-only usage of anonymous shared vs exclusive terminal identities across the full nominated candidate group; no selected match.")
    if g["comparison"]=="withheld":
        require(g["snapshots"] is None and f["snapshots"] is None and g["withheld_child_count"]==len(f["withheld_reasons"]))
        r["withheld_child_count"]=g["withheld_child_count"];return r
    require(g["comparison"]=="compared" and not f["withheld_reasons"])
    r["snapshots"]={}
    for side in ("before","after"):
        gs=g["snapshots"][side];fs=f["snapshots"][side]
        require(gs["actual_terminal_status"]==fs["actual_terminal_status"]=="blocked_upstream_for_all_group_children")
        r["snapshots"][side]=analyze(fs["terminals"],gs,n,lo,hi)
    require(len(canon(r))+1<=MAX_OUTPUT)
    return r
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT+1);require(len(raw)<=MAX_INPUT)
        q=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=unique,parse_int=integer,parse_float=real,parse_constant=constant)
        b=canon(audit(q))+b"\n"
    except PinError:
        print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,AttributeError,IndexError,RecursionError,OverflowError,subprocess.TimeoutExpired,OSError):
        print('{"error":"INVALID_SHARED_TERMINAL_PROFILE"}',file=sys.stderr);return 2
    sys.stdout.buffer.write(b);return 0
if __name__=="__main__":raise SystemExit(main())
