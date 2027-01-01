"""Anonymous explicit reference membership for actual supplied typed chains."""
import hashlib,itertools,json,math,re,struct,subprocess,sys,tempfile
from collections import Counter,defaultdict
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS=(
("portable_lattice/l07/terminal-cohort-continuity/cohort_continuity.py",10181,"42d019e1c5a17d3ad1328eb1fe8b6292ea4cec582e0845ff62665cbbbbf67ce5"),
("portable_lattice/l07/observed-chain-continuity/observed_chain_continuity.py",7859,"2ef8daa51e697e4dfb4fe430e0b4606039ba41a1984fe0d3a4707a01070ce124"),
("portable_lattice/l07/typed-chain/typed_chain.py",5222,"5a426c804f5c880bb1639dd5dc4667d3ddfb4229676ce3d33a21a14fadc4ecc9"),
("portable_lattice/l07/foreign_key_audit.py",5004,"38e610a730148306577e502015fc400eda5f2a4f2f3d9e866e4a22c81e3fbc17"))
MAX_INPUT=1048576+65536
MAX_L=1048576+4096
MAX_OUTPUT=1048576
AXES=("bridge_before","terminal_before","bridge_after","terminal_after")
STATES=("in","out","unavailable")
def need(v):
    if not v:raise ValueError("INVALID_REFERENCE_SCOPE")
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
def typed(v):
    t=type(v)
    if t is bool:return ("bool",v)
    if t is int:need(abs(v)<=2**53-1);return ("int",v)
    if t is float:need(math.isfinite(v));return ("float",struct.pack(">d",v))
    if t is str:need(len(v)<=4096 and not any(0xD800<=ord(c)<=0xDFFF for c in v));return ("str",v)
    raise ValueError("INVALID_SCOPE_SCALAR")
def key(row,fields):
    if any(f not in row or row[f] is None for f in fields):return None
    return tuple(typed(row[f]) for f in fields)
def scope(tuples,arity):
    need(type(tuples) is list and 1<=len(tuples)<=16 and 1<=arity<=16)
    out=set()
    for x in tuples:
        need(type(x) is list and len(x)==arity);k=tuple(typed(v) for v in x);need(k not in out);out.add(k)
    return out
def actual(req,pin):
    need(type(pin) is str and re.fullmatch("[0-9a-f]{64}",pin) is not None)
    raw=canon(req);need(len(raw)<=MAX_L)
    held=[]
    for rel,n,h in PINS:
        p=ROOT/rel;need(not p.is_symlink() and not p.parent.is_symlink())
        with p.open("rb") as f:b=f.read(n+1)
        need(len(b)==n and sha(b)==h);held.append((rel,b))
    with tempfile.TemporaryDirectory(prefix="l07-scope-reviewed-") as td:
        root=Path(td)
        for rel,b in held:
            p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
        r=subprocess.run([sys.executable,"-I","-B",str(root/PINS[0][0])],input=raw,capture_output=True,cwd=td,timeout=150,env={"PATH":"/usr/bin:/bin","LC_ALL":"C","TZ":"UTC"})
    need(r.returncode==0 and not r.stderr and len(r.stdout)<=MAX_OUTPUT and sha(r.stdout)==pin)
    v=decode(r.stdout);need(canon(v)+b"\n"==r.stdout and v["schema"]=="pocket.lattice.l07.terminal_cohort_continuity.v1" and v["input_sha256"]==sha(raw))
    need(v["chain_stdout_sha256"]==req["chain_stdout_sha256"] and all(v[k] is False for k in ("identity_inferred","assignment_selected","raw_identity_disclosed","actual_relationship_mutated")))
    return v
def lookup(row,fields,rows,target_fields):
    k=key(row,fields)
    if k is None:return None
    matches=[r for r in rows if key(r,target_fields)==k]
    return matches[0] if len(matches)==1 else None
def unique_identity(row,fields,rows):
    if row is None:return None
    k=key(row,fields)
    return k if k is not None and sum(key(r,fields)==k for r in rows)==1 else None
def side(q,name):
    s=q[name];children,bridges,parents=(s[x] for x in ("children","bridges","parents"));need(all(len(z)<=256 for z in (children,bridges,parents)))
    out={}
    for c in children:
        ci=key(c,q["child_identity_keys"]);need(ci is not None and ci not in out)
        b=lookup(c,q["child_keys"],bridges,q["bridge_keys"])
        p=lookup(b,q["bridge_parent_keys"],parents,q["parent_keys"]) if b is not None else None
        bi=unique_identity(b,q["bridge_identity_keys"],bridges);ti=unique_identity(p,q["terminal_identity_keys"],parents)
        out[ci]=(bi,ti)
    return out
def hist(g):
    return [{"cohort_size":k,"cohort_count":n} for k,n in sorted(Counter(g.values()).items())]
def verify_l(a,b,v):
    shared=set(a)&set(b);roster=dict(before=len(a),after=len(b),shared=len(shared),removed=len(set(a)-set(b)),added=len(set(b)-set(a)),union=len(set(a)|set(b)))
    need(v["roster"]==roster)
    availability={}
    for label,g in (("before",a),("after",b)):
        counts=Counter(t for _,t in g.values() if t is not None);n=sum(counts.values())
        availability[label]=dict(actual_reached_terminal_identity_available=n,unavailable=len(g)-n,distinct_available_terminals=len(counts),available_fan_in_histogram=hist(counts))
    need(v["whole_side_availability"]==availability)
    qual=Counter();ids=[]
    for i in shared:
        x,y=a[i][1] is not None,b[i][1] is not None
        qual["both_available" if x and y else "before_only_available" if x else "after_only_available" if y else "both_unavailable"]+=1
        if x and y:ids.append(i)
    need(v["shared_comparability"]=={k:qual[k] for k in ("both_available","before_only_available","after_only_available","both_unavailable")})
    n=len(ids);need(v["comparable_children"]==n)
    g0=Counter(a[i][1] for i in ids);g1=Counter(b[i][1] for i in ids)
    need(v["comparable_fan_in_histogram"]==dict(before=hist(g0),after=hist(g1)) and v["comparable_terminal_cohort_count"]==dict(before=len(g0),after=len(g1)))
    changed=sum(a[i][1]!=b[i][1] for i in ids);need(v["comparable_terminal_identity_change"]==dict(same=n-changed,changed=changed))
    pair=Counter()
    for i,j in itertools.combinations(ids,2):
        x,y=a[i][1]==a[j][1],b[i][1]==b[j][1]
        pair["both_same" if x and y else "before_only_same" if x else "after_only_same" if y else "neither_same"]+=1
    need(v["pair_counts"]=={k:pair[k] for k in ("both_same","before_only_same","after_only_same","neither_same")} and v["pair_denominator"]==n*(n-1)//2)
    dest=defaultdict(set);origin=defaultdict(set)
    for i in ids:dest[a[i][1]].add(b[i][1]);origin[b[i][1]].add(a[i][1])
    need(v["split_before_cohort_count"]==sum(len(s)>1 for s in dest.values()) and v["merged_after_cohort_count"]==sum(len(s)>1 for s in origin.values()))
    need(v["classification"]==("empty_comparable_population" if not n else "single_comparable_child_no_pairs" if n==1 else "pairwise_defined"))
    return roster,shared
def member(k,ref):
    return "unavailable" if k is None else "in" if k in ref else "out"
def state(x,bs,ts):return (member(x[0],bs),member(x[1],ts))
def joint(x):
    if "unavailable" in x:return "unavailable"
    return "in" if x==("in","in") else "out"
def histogram(h):
    return [{"states":list(k),"count":v} for k,v in sorted(h.items())]
def summary(s):
    j=Counter(joint(x) for x in s.values());n=len(s)
    need(sum(j.values())==n)
    return dict(count=n,patterns=histogram(Counter(s.values())),joint_counts={k:j[k] for k in STATES})
def audit(q):
    exact(q,("cohort_request","cohort_stdout_sha256","bridge_scope","terminal_scope"));c=q["cohort_request"]
    exact(c,("chain_request","chain_stdout_sha256"));req=c["chain_request"]
    # All source field and row grammar independently validated by actual L/K before calculation.
    bs=scope(q["bridge_scope"],len(req["bridge_identity_keys"]));ts=scope(q["terminal_scope"],len(req["terminal_identity_keys"]))
    l=actual(c,q["cohort_stdout_sha256"]);a=side(req,"before");b=side(req,"after");roster,shared=verify_l(a,b,l)
    s={i:state(x,bs,ts) for i,x in a.items()};t={i:state(x,bs,ts) for i,x in b.items()}
    patterns=Counter(s[i]+t[i] for i in shared);need(len(patterns)<=81 and sum(patterns.values())==roster["shared"])
    shift=Counter();direct=Counter()
    for p,n in patterns.items():
        x,y=joint(p[:2]),joint(p[2:]);shift[(x,y)]+=n
    for i in shared:direct[(joint(s[i]),joint(t[i]))]+=1
    need(shift==direct and sum(shift.values())==roster["shared"])
    turn=dict(retained=shift[("in","in")],lost=shift[("in","out")],gained=shift[("out","in")],outside_both=shift[("out","out")],membership_unavailable=sum(n for (x,y),n in shift.items() if "unavailable" in (x,y)))
    need(sum(turn.values())==roster["shared"])
    sb=summary({i:s[i] for i in shared});sa=summary({i:t[i] for i in shared})
    need(Counter({k:sum(n for (a,b),n in shift.items() if a==k) for k in STATES})==Counter(sb["joint_counts"]))
    need(Counter({k:sum(n for (a,b),n in shift.items() if b==k) for k in STATES})==Counter(sa["joint_counts"]))
    return dict(schema="pocket.lattice.l07.reference_scope_continuity.v1",input_sha256=sha(canon(q)),cohort_stdout_sha256=q["cohort_stdout_sha256"],roster=roster,scope_cardinality=dict(bridge=len(bs),terminal=len(ts)),axes=list(AXES),
        whole_side_scope=dict(before=summary(s),after=summary(t)),shared_side_scope=dict(before=sb,after=sa),
        removed_scope=summary({i:s[i] for i in set(a)-set(b)}),added_scope=summary({i:t[i] for i in set(b)-set(a)}),
        shared_scope_patterns=histogram(patterns),shared_joint_scope_transitions=histogram(shift),joint_scope_turnover=turn,
        scope="Anonymous literal membership of caller-declared explicit bridge/terminal identity tuples in actual supplied chain; unavailable is never OUT. No inferred relationship, source ranking, remap, identity or persistence.",
        identity_inferred=False,assignment_selected=False,raw_identity_disclosed=False,actual_relationship_mutated=False)
def main():
    try:
        need(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_INPUT+1);need(len(raw)<=MAX_INPUT)
        q=decode(raw);need(len(canon(q))<=MAX_INPUT);out=canon(audit(q))+b"\n";need(len(out)<=MAX_OUTPUT)
    except (ValueError,TypeError,KeyError,IndexError,UnicodeError,RecursionError,OverflowError,OSError,subprocess.SubprocessError):
        print('{"error":"INVALID_REFERENCE_SCOPE_OR_PIN"}',file=sys.stderr);return 2
    sys.stdout.buffer.write(out);return 0
if __name__=="__main__":raise SystemExit(main())
