"""Fixed content-bound declared route + anonymous scope evidence contract."""
import collections,hashlib,json,math,os,re,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS=[["portable_lattice/l07/foreign_key_audit.py",5004,"38e610a730148306577e502015fc400eda5f2a4f2f3d9e866e4a22c81e3fbc17"],["portable_lattice/l07/typed-chain/typed_chain.py",5222,"5a426c804f5c880bb1639dd5dc4667d3ddfb4229676ce3d33a21a14fadc4ecc9"],["portable_lattice/l07/observed-chain-continuity/observed_chain_continuity.py",7859,"2ef8daa51e697e4dfb4fe430e0b4606039ba41a1984fe0d3a4707a01070ce124"],["portable_lattice/l17/provenance_dag.py",8332,"ae966054e98e7fceaee2b89630af0ea2c84164eec0397fdefc7c7ad7778289a6"],["portable_lattice/l17/relationship-path-integrity/relationship_path_integrity.py",10073,"dc23247642c53e2cd1565cf4dd1751e11ddaa86c0f28acb4bda10b128a535721"],["portable_lattice/l17/relationship-support-bottleneck/bottleneck.py",7320,"52b0fe7f796b212c2ebae7ff53bc83a965bc290827017ec7431963d95861abcc"],["portable_lattice/l17/nominated-route-family/routes.py",7633,"f7ecb92b1ad37e9614c8c3b6e40d0ca2a8ddb56957716c25ac3185177be80a3d"],["portable_lattice/l17/nominated-route-revalidation/revalidation.py",9505,"600c47722a0ada84adcfa5d5cfea371a6ec22768b02567ac4d35aad875c1b577"],["portable_lattice/l17/observed-route-coherence/coherence.py",17229,"5378f8a437f01a5aa5cf2e4a5070f68d2439a5a1f4348458adbf37ceed738a05"],["portable_lattice/l07/terminal-cohort-continuity/cohort_continuity.py",10181,"42d019e1c5a17d3ad1328eb1fe8b6292ea4cec582e0845ff62665cbbbbf67ce5"],["portable_lattice/l07/reference-scope-continuity/scope_continuity.py",10491,"5389437b3c657a47787bd8dd90f282eae431a9e6bb45c71bdc2b2e86a15c128e"]]
D="portable_lattice/l17/observed-route-coherence/coherence.py"
M="portable_lattice/l07/reference-scope-continuity/scope_continuity.py"
LIMIT=5*1024*1024;OUTPUT=262144
STATES=("in","out","unavailable")
CLASSES=("all_checked_pass","failure_only","unreviewed_only","failure_and_unreviewed")
class PinError(ValueError):pass
def need(v):
    if not v:raise ValueError("INVALID_NOMINATED_SCOPE_EVIDENCE")
def exact(v,keys):need(type(v) is dict and set(v)==set(keys))
def canon(v,ascii=True):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=ascii,allow_nan=False).encode("ascii" if ascii else "utf-8","strict")
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(pairs):
    d={}
    for k,v in pairs:need(k not in d);d[k]=v
    return d
def integer(s):need(len(s)<=17);return int(s)
def real(s):f=float(s);need(math.isfinite(f));return f
def bad(_):raise ValueError("INVALID_NUMBER")
def decode(b):return json.loads(b.decode("utf-8","strict"),object_pairs_hook=unique,parse_int=integer,parse_float=real,parse_constant=bad)
def pinned():
    out=[]
    for rel,n,h in PINS:
        p=ROOT/rel
        try:
            if p.is_symlink() or p.parent.is_symlink():raise PinError()
            with p.open("rb") as f:b=f.read(n+1)
        except OSError:raise PinError() from None
        if len(b)!=n or sha(b)!=h:raise PinError()
        out.append((rel,b))
    return out
def actual(root,entry,q,h,cap,input_label):
    need(entry in (D,M) and type(h) is str and re.fullmatch("[0-9a-f]{64}",h) is not None)
    b=canon(q);need(len(b)<=cap)
    p=subprocess.run([sys.executable,"-I","-B",str(root/entry)],input=b,cwd=root,env={"PATH":os.defpath,"LC_ALL":"C","TZ":"UTC"},capture_output=True,timeout=360)
    need(p.returncode==0 and not p.stderr and len(p.stdout)<=1048576 and sha(p.stdout)==h)
    r=decode(p.stdout);need(canon(r)+b"\n"==p.stdout and r[input_label]==sha(b));return r
def token(v):
    t=type(v)
    if t is bool:return ("boolean",v)
    if t is int:need(abs(v)<=2**53-1);return ("integer",v)
    if t is float:need(math.isfinite(v));return ("real",v.hex())
    if t is str:need(len(v)<=4096 and not any(0xD800<=ord(c)<=0xDFFF for c in v));return ("text",v)
    raise ValueError("INVALID_SCALAR")
def key(row,fields):
    if any(f not in row for f in fields):return "absent",None
    if any(row[f] is None for f in fields):return "null",None
    return "valid",tuple(token(row[f]) for f in fields)
def scope(v,fields):
    need(type(v) is list and 1<=len(v)<=16 and 1<=len(fields)<=16)
    out=[]
    for x in v:
        need(type(x) is list and len(x)==len(fields))
        k=tuple(token(a) for a in x);need(k not in out);out.append(k)
    return out
def loc(row,fields,other,otherfields):
    st,k=key(row,fields)
    if st!="valid":return st,None
    i=[i for i,r in enumerate(other) if key(r,otherfields)==("valid",k)]
    return ("valid",i[0]) if len(i)==1 else ("ambiguous" if i else "orphan",None)
def fk(parents,children,pk,ck):
    pkv=[key(r,pk) for r in parents]
    pc=collections.Counter(st if st!="valid" else "unique" if pkv.count((st,k))==1 else "duplicate" for st,k in pkv)
    cc=collections.Counter(loc(c,ck,parents,pk)[0] for c in children)
    detail="checked_fk_failure" if pc["unique"]!=len(parents) or cc["valid"]!=len(children) else "empty_children_unqualified" if not children else "checked_fk_pass"
    status="checked_fail" if detail=="checked_fk_failure" else "unreviewed" if detail=="empty_children_unqualified" else "checked_pass"
    return dict(status=status,detail=detail,counts=dict(parents=dict(input=len(parents),**{z:pc[z] for z in ("unique","duplicate","absent","null")}),children=dict(input=len(children),**{z:cc[z] for z in ("valid","ambiguous","orphan","absent","null")})))
def route_class(checks):
    st={x["status"] for x in checks}
    return "failure_and_unreviewed" if "checked_fail" in st and "unreviewed" in st else "failure_only" if "checked_fail" in st else "unreviewed_only" if "unreviewed" in st else "all_checked_pass"
def member(row,rows,fields,refs):
    if row is None:return "unavailable",None
    s,k=key(row,fields)
    if s!="valid" or sum(key(x,fields)==(s,k) for x in rows)!=1:return "unavailable",None
    return ("in" if k in refs else "out"),k
def coverage(rows,fields,refs,reached):
    hist=collections.Counter(sum(key(r,fields)==("valid",x) for r in rows) for x in refs)
    v=dict(nominated=len(refs),absent=hist[0],unique=hist[1],duplicate=sum(n for k,n in hist.items() if k>1),reached_unique=sum(x in reached for x in refs))
    need(v["absent"]+v["unique"]+v["duplicate"]==v["nominated"] and v["reached_unique"]<=v["unique"]);return v
def side(k,g,bindings,bs,ts):
    # Only D content-bound and G checked literal arrays are used below.
    role={bindings["child_dataset_id"]:"children",bindings["bridge_dataset_id"]:"bridges",bindings["terminal_dataset_id"]:"parents"}
    rows={role[x["dataset_id"]]:x["rows"] for x in g["dataset_rows"]}
    need(len(g["dataset_rows"])==3 and set(rows)==set(role.values()) and sum(map(len,rows.values()))<=128)
    c,b,p=(rows[n] for n in ("children","bridges","parents"))
    brkeys=k["bridge_identity_keys"];tekeys=k["terminal_identity_keys"]
    out={};rb=set();rt=set()
    for child in c:
        st,i=key(child,k["child_identity_keys"]);need(st=="valid" and i not in out)
        _,j=loc(child,k["child_keys"],b,k["bridge_keys"])
        bridge=b[j] if j is not None else None
        _,t=loc(bridge,k["bridge_parent_keys"],p,k["parent_keys"]) if bridge is not None else ("unreached",None)
        terminal=p[t] if t is not None else None
        x,bk=member(bridge,b,brkeys,bs);y,tk=member(terminal,p,tekeys,ts)
        if bk is not None:rb.add(bk)
        if tk is not None:rt.add(tk)
        out[i]=(x,y)
    checks=[fk(p,b,k["parent_keys"],k["bridge_parent_keys"]),fk(b,c,k["bridge_keys"],k["child_keys"])]
    cov=dict(bridge=coverage(b,brkeys,bs,rb),terminal=coverage(p,tekeys,ts,rt))
    return out,cov,checks,rows
def joint(states):return "unavailable" if "unavailable" in states else "in" if states==("in","in") else "out"
def hist(items):return [dict(states=list(k),count=n) for k,n in sorted(collections.Counter(items).items())]
def summary(items):
    items=list(items);h=collections.Counter(joint(x) for x in items)
    return dict(count=len(items),joint_counts={k:h[k] for k in STATES},patterns=hist(items))
def audit(q):
    exact(q,("coherence_request","coherence_stdout_sha256","scope_request","scope_stdout_sha256","contract"))
    d=q["coherence_request"];m=q["scope_request"];c=q["contract"]
    exact(d,("chain_request","chain_stdout_sha256","route_request","route_stdout_sha256","binding"))
    exact(m,("cohort_request","cohort_stdout_sha256","bridge_scope","terminal_scope"))
    l=m["cohort_request"];exact(l,("chain_request","chain_stdout_sha256"))
    k=d["chain_request"]
    need(canon(k)==canon(l["chain_request"]) and d["chain_stdout_sha256"]==l["chain_stdout_sha256"])
    exact(c,("min_shared","min_joint_retained","max_joint_lost","max_membership_unavailable","require_all_checked_pass_both"))
    need(all(type(c[x]) is int and 0<=c[x]<=128 for x in c if x!="require_all_checked_pass_both") and type(c["require_all_checked_pass_both"]) is bool)
    # All literal buffers validated before either actual producer is activated.
    source=pinned()
    with tempfile.TemporaryDirectory(prefix="l17-nominated-scope-") as td:
        root=Path(td)
        for rel,b in source:
            p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
        dr=actual(root,D,d,q["coherence_stdout_sha256"],3*1048576+8192,"request_sha256")
        mr=actual(root,M,m,q["scope_stdout_sha256"],1048576+65536,"input_sha256")
    need(dr["schema"]=="pocket.lattice.l17.observed_route_coherence.v1" and dr["same_exact_supplied_rows_and_contracts"] is True and dr["whole_table_fk_count_receipts_exact"] is True and dr["chain_stdout_sha256"]==d["chain_stdout_sha256"] and dr["route_stdout_sha256"]==d["route_stdout_sha256"])
    need(all(dr[z] is False for z in ("actual_lineage_verified","source_authenticity_verified","identity_inferred","actual_execution_performed","raw_rows_disclosed")))
    need(mr["schema"]=="pocket.lattice.l07.reference_scope_continuity.v1" and mr["cohort_stdout_sha256"]==m["cohort_stdout_sha256"] and all(mr[z] is False for z in ("identity_inferred","assignment_selected","raw_identity_disclosed","actual_relationship_mutated")))
    bs=scope(m["bridge_scope"],k["bridge_identity_keys"]);ts=scope(m["terminal_scope"],k["terminal_identity_keys"])
    need(mr["scope_cardinality"]==dict(bridge=len(bs),terminal=len(ts)))
    coverage_report={};routes={};sides=[]
    for label in ("before","after"):
        g=d["route_request"][label]["request"]["bottleneck_request"]["relationship_request"]
        a,cov,checks,rows=side(k,g,d["binding"],bs,ts)
        need(canon(rows,False)==canon(k[label],False))
        status=route_class(checks);need(status==dr["route_class_"+label] and checks==dr["sides"][label]["whole_table_checks"])
        routes[label]=status;coverage_report[label]=cov;sides.append(a)
    a,b=sides;shared=set(a)&set(b);removed=set(a)-set(b);added=set(b)-set(a)
    roster=dict(before=len(a),after=len(b),shared=len(shared),removed=len(removed),added=len(added),union=len(set(a)|set(b)))
    need(roster==mr["roster"] and dr["shared_child_count"]==len(shared) and mr["axes"]==["bridge_before","terminal_before","bridge_after","terminal_after"])
    patterns=hist(a[i]+b[i] for i in shared);shifts=collections.Counter((joint(a[i]),joint(b[i])) for i in shared)
    turn=dict(retained=shifts["in","in"],lost=shifts["in","out"],gained=shifts["out","in"],outside_both=shifts["out","out"],membership_unavailable=sum(n for k,n in shifts.items() if "unavailable" in k))
    need(len(patterns)<=81 and sum(x["count"] for x in patterns)==sum(turn.values())==len(shared))
    need(mr["shared_scope_patterns"]==patterns and mr["shared_joint_scope_transitions"]==[dict(states=list(k),count=v) for k,v in sorted(shifts.items())] and mr["joint_scope_turnover"]==turn)
    need(mr["whole_side_scope"]==dict(before=summary(a.values()),after=summary(b.values())) and mr["shared_side_scope"]==dict(before=summary(a[i] for i in shared),after=summary(b[i] for i in shared)))
    need(mr["added_scope"]==summary(b[i] for i in added) and mr["removed_scope"]==summary(a[i] for i in removed))
    values=dict(min_shared=(len(shared),lambda x,y:x>=y),min_joint_retained=(turn["retained"],lambda x,y:x>=y),max_joint_lost=(turn["lost"],lambda x,y:x<=y),max_membership_unavailable=(turn["membership_unavailable"],lambda x,y:x<=y))
    criteria={z:dict(observed=v,declared=c[z],status="withheld" if not shared else "met" if pred(v,c[z]) else "not_met") for z,(v,pred) in values.items()}
    route_status="not_requested" if not c["require_all_checked_pass_both"] else "not_met" if any("failure" in v for v in routes.values()) else "withheld" if any("unreviewed" in v for v in routes.values()) else "met"
    criteria["require_all_checked_pass_both"]=dict(declared=c["require_all_checked_pass_both"],status=route_status)
    statuses={z["status"] for z in criteria.values()}
    disposition="withheld" if not shared else "not_met" if "not_met" in statuses else "withheld" if "withheld" in statuses else "met"
    return dict(schema="pocket.lattice.l17.nominated_scope_evidence.v1",request_sha256=sha(canon(q)),coherence_stdout_sha256=q["coherence_stdout_sha256"],scope_stdout_sha256=q["scope_stdout_sha256"],same_content_bound_rows_and_ordered_contract=True,independent_scope_and_route_count_checks=True,route_classes=routes,literal_scope_coverage=coverage_report,roster=roster,shared_scope_patterns=patterns,joint_scope_turnover=turn,criteria=criteria,evidence_disposition=disposition,scope="Caller mathematical evidence criteria only; literal coverage is not reached membership, whole-table route checks are not scoped continuity. Zero shared withheld. No automatic authorization or real-world conclusion.",actual_lineage_verified=False,source_authenticity_verified=False,identity_inferred=False,automatic_action_performed=False,raw_rows_disclosed=False)
def main():
    try:
        need(not sys.argv[1:]);raw=sys.stdin.buffer.read(LIMIT+1);need(len(raw)<=LIMIT);q=decode(raw);need(len(canon(q))<=LIMIT)
        out=canon(audit(q))+b"\n";need(len(out)<=OUTPUT);sys.stdout.buffer.write(out);return 0
    except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,IndexError,AttributeError,OverflowError,RecursionError,OSError,subprocess.SubprocessError):print('{"error":"INVALID_NOMINATED_SCOPE_EVIDENCE"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
