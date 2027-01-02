"""Exact anonymous terminal co-membership turnover of actual supplied K chain."""
import hashlib,itertools,json,math,re,subprocess,sys,tempfile
from collections import Counter,defaultdict
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS=(
("portable_lattice/l07/observed-chain-continuity/observed_chain_continuity.py",7859,"2ef8daa51e697e4dfb4fe430e0b4606039ba41a1984fe0d3a4707a01070ce124"),
("portable_lattice/l07/typed-chain/typed_chain.py",5222,"5a426c804f5c880bb1639dd5dc4667d3ddfb4229676ce3d33a21a14fadc4ecc9"),
("portable_lattice/l07/foreign_key_audit.py",5004,"38e610a730148306577e502015fc400eda5f2a4f2f3d9e866e4a22c81e3fbc17"))
MAX_INPUT=1048576+4096
MAX_OUTPUT=1048576
LOOKUP=("child_keys","bridge_keys","bridge_parent_keys","parent_keys")
AXES=("bridge_before","bridge_after","terminal_before","terminal_after","child_fk","bridge_identity","bridge_outbound_fk","terminal_identity")
PAIR_STATES=("both_same","before_only_same","after_only_same","neither_same")
def need(v):
    if not v:raise ValueError("INVALID_COHORT_CONTINUITY")
def exact(x,keys):need(type(x) is dict and set(x)==set(keys))
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def obj(pairs):
    d={}
    for k,v in pairs:need(k not in d);d[k]=v
    return d
def integer(s):need(len(s)<=17);return int(s)
def floating(s):
    f=float(s);need(math.isfinite(f));return f
def bad(_):raise ValueError("INVALID_NUMBER")
def decode(raw):return json.loads(raw.decode("utf-8","strict"),object_pairs_hook=obj,parse_int=integer,parse_float=floating,parse_constant=bad)
def actual(req,pin):
    need(type(pin) is str and re.fullmatch("[0-9a-f]{64}",pin) is not None)
    raw=canon(req);need(len(raw)<=1048576)
    held=[]
    for rel,n,h in PINS:
        p=ROOT/rel;need(not p.is_symlink() and not p.parent.is_symlink())
        with p.open("rb") as f:b=f.read(n+1)
        need(len(b)==n and sha(b)==h);held.append((rel,b))
    with tempfile.TemporaryDirectory(prefix="l07-cohort-reviewed-") as td:
        root=Path(td)
        for rel,b in held:
            p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
        r=subprocess.run([sys.executable,"-I","-B",str(root/PINS[0][0])],input=raw,capture_output=True,cwd=td,timeout=120,env={"PATH":"/usr/bin:/bin","LC_ALL":"C","TZ":"UTC"})
    need(r.returncode==0 and not r.stderr and len(r.stdout)<=MAX_OUTPUT and sha(r.stdout)==pin)
    report=decode(r.stdout);need(canon(report)+b"\n"==r.stdout)
    need(report["schema"]=="pocket.lattice.l07.observed_chain_continuity.v1" and report["request_sha256"]==sha(raw) and report["axes"]==list(AXES))
    need(report["source_pins"]=={"typed-chain/typed_chain.py":PINS[1][2],"foreign_key_audit.py":PINS[2][2]})
    return report
def typed(v):
    # Separate exact JSON scalar types; real binary64 hex retains signed zero.
    return (type(v).__name__,v.hex() if type(v) is float else v)
def key(r,fields):
    if any(f not in r for f in fields):return "absent",None
    if any(r[f] is None for f in fields):return "null",None
    return "valid",tuple(typed(r[f]) for f in fields)
def index(rows,fields):
    out=defaultdict(list)
    for row in rows:
        status,k=key(row,fields)
        if status=="valid":out[k].append(row)
    return out
def lookup(row,fields,d):
    status,k=key(row,fields)
    if status!="valid":return status,None
    found=d.get(k,[])
    return ("valid",found[0]) if len(found)==1 else ("ambiguous" if found else "orphan",None)
def identity(row,fields,d):
    if row is None:return "unreached",None
    status,k=key(row,fields)
    if status!="valid":return status,None
    return ("valid",k) if len(d.get(k,[]))==1 else ("ambiguous",None)
def compare(a,b):
    if a[0]!="valid" or b[0]!="valid":return "unavailable"
    return "same" if a[1]==b[1] else "changed"
def compute_side(q,side,receipt):
    s=q[side];children,bridges,parents=(s["children"],s["bridges"],s["parents"])
    need(all(len(x)<=256 for x in (children,bridges,parents)))
    by_bridge=index(bridges,q["bridge_keys"]);by_terminal=index(parents,q["parent_keys"])
    bridge_ids=index(bridges,q["bridge_identity_keys"]);terminal_ids=index(parents,q["terminal_identity_keys"])
    out={};chain=Counter();availability={k:Counter() for k in AXES[4:]}
    for c in children:
        status,ci=key(c,q["child_identity_keys"]);need(status=="valid" and ci not in out)
        bs,b=lookup(c,q["child_keys"],by_bridge)
        ts,p=lookup(b,q["bridge_parent_keys"],by_terminal) if b is not None else ("blocked_upstream",None)
        sig=(bs,ts,key(c,q["child_keys"]),identity(b,q["bridge_identity_keys"],bridge_ids),
             key(b,q["bridge_parent_keys"]) if b is not None else ("unreached",None),identity(p,q["terminal_identity_keys"],terminal_ids))
        out[ci]=sig;chain[(bs,ts)]+=1
        for label,val in zip(AXES[4:],sig[2:]):availability[label][val[0]]+=1
    need(receipt["chain_status"]==[{"states":list(x),"count":n} for x,n in sorted(chain.items())])
    need(receipt["availability"]=={k:dict(v) for k,v in availability.items()})
    raw=canon({**s,**{k:q[k] for k in LOOKUP}});need(receipt["a_input_sha256"]==sha(raw))
    return out
def roster_counts(a,b):
    shared=set(a)&set(b);removed=set(a)-set(b);added=set(b)-set(a)
    return {"before":len(a),"after":len(b),"shared":len(shared),"removed":len(removed),"added":len(added),"union":len(set(a)|set(b))}
def qualified(sig):return sig[1]=="valid" and sig[5][0]=="valid"
def hist(groups):
    out=Counter(groups.values());return [{"cohort_size":size,"cohort_count":n} for size,n in sorted(out.items())]
def choose2(n):return n*(n-1)//2
def audit(q):
    exact(q,("chain_request","chain_stdout_sha256"));req=q["chain_request"];report=actual(req,q["chain_stdout_sha256"])
    a=compute_side(req,"before",report["side_receipts"]["before"]);b=compute_side(req,"after",report["side_receipts"]["after"])
    roster=roster_counts(a,b);need(report["roster"]==roster);shared=set(a)&set(b)
    joint=Counter((a[i][0],b[i][0],a[i][1],b[i][1],*(compare(a[i][z],b[i][z]) for z in range(2,6))) for i in shared)
    need(report["shared_joint"]==[{"states":list(k),"count":v} for k,v in sorted(joint.items())])
    eligibility=Counter();comparable=[]
    for i in shared:
        x,y=qualified(a[i]),qualified(b[i])
        eligibility["both_available" if x and y else "before_only_available" if x else "after_only_available" if y else "both_unavailable"]+=1
        if x and y:comparable.append(i)
    eligibility={k:eligibility[k] for k in ("both_available","before_only_available","after_only_available","both_unavailable")}
    n=len(comparable);need(n==eligibility["both_available"] and sum(eligibility.values())==roster["shared"] and n<=256)
    before_map={i:a[i][5][1] for i in comparable};after_map={i:b[i][5][1] for i in comparable}
    bg=Counter(before_map.values());ag=Counter(after_map.values());ct=Counter((before_map[i],after_map[i]) for i in comparable)
    need(sum(bg.values())==sum(ag.values())==sum(ct.values())==n)
    row=Counter();col=Counter();dest=defaultdict(set);origin=defaultdict(set)
    for (x,y),v in ct.items():row[x]+=v;col[y]+=v;dest[x].add(y);origin[y].add(x)
    need(row==bg and col==ag)
    total=choose2(n);both=sum(choose2(v) for v in ct.values());bs=sum(choose2(v) for v in bg.values());ats=sum(choose2(v) for v in ag.values())
    counts={"both_same":both,"before_only_same":bs-both,"after_only_same":ats-both,"neither_same":total-bs-ats+both}
    need(sum(counts.values())==total and min(counts.values())>=0)
    direct=Counter()
    for u,v in itertools.combinations(comparable,2):
        x=before_map[u]==before_map[v];y=after_map[u]==after_map[v]
        direct["both_same" if x and y else "before_only_same" if x else "after_only_same" if y else "neither_same"]+=1
    need(counts=={k:direct[k] for k in PAIR_STATES})
    changes=sum(before_map[i]!=after_map[i] for i in comparable)
    need(changes==sum(v for k,v in joint.items() if k[-1]=="changed") and n-changes==sum(v for k,v in joint.items() if k[-1]=="same"))
    # Separate actual availability counts for each whole side from the restricted comparable set.
    avail={}
    for side,z in (("before",a),("after",b)):
        g=Counter(s[5][1] for s in z.values() if qualified(s));av=sum(g.values())
        avail[side]={"actual_reached_terminal_identity_available":av,"unavailable":len(z)-av,"distinct_available_terminals":len(g),"available_fan_in_histogram":hist(g)}
    return dict(schema="pocket.lattice.l07.terminal_cohort_continuity.v1",input_sha256=sha(canon(q)),chain_stdout_sha256=q["chain_stdout_sha256"],roster=roster,whole_side_availability=avail,
       shared_comparability=eligibility,comparable_children=n,comparable_terminal_identity_change={"same":n-changes,"changed":changes},
       comparable_fan_in_histogram={"before":hist(bg),"after":hist(ag)},comparable_terminal_cohort_count={"before":len(bg),"after":len(ag)},
       pair_denominator=total,pair_counts=counts,split_before_cohort_count=sum(len(x)>1 for x in dest.values()),merged_after_cohort_count=sum(len(x)>1 for x in origin.values()),
       classification="empty_comparable_population" if not n else "single_comparable_child_no_pairs" if n==1 else "pairwise_defined",
       scope="Anonymous co-membership topology of explicitly supplied shared child identities and unique actually reached declared terminal identities; no remap, persistence, causation or inferred relationship.",
       identity_inferred=False,assignment_selected=False,raw_identity_disclosed=False,actual_relationship_mutated=False)
def main():
    try:
        need(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_INPUT+1);need(len(raw)<=MAX_INPUT)
        q=decode(raw);need(len(canon(q))<=MAX_INPUT);out=canon(audit(q))+b"\n";need(len(out)<=MAX_OUTPUT)
    except (ValueError,TypeError,KeyError,IndexError,UnicodeError,RecursionError,OverflowError,OSError,subprocess.SubprocessError):
        print('{"error":"INVALID_COHORT_OR_PIN"}',file=sys.stderr);return 2
    sys.stdout.buffer.write(out);return 0
if __name__=="__main__":raise SystemExit(main())
