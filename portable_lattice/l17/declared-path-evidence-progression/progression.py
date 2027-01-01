"""Fixed exact declared path evidence progression, not actual lineage."""
import collections,hashlib,heapq,json,math,os,re,subprocess,sys,tempfile
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS=[["portable_lattice/l17/declared-path-evidence-contract/path_contract.py",8964,"a2f86921b55c32a5810db4088fa363d4ede00c8418c0711014520f34c3f7bb17"],["portable_lattice/l17/relationship-path-integrity/relationship_path_integrity.py",10073,"dc23247642c53e2cd1565cf4dd1751e11ddaa86c0f28acb4bda10b128a535721"],["portable_lattice/l17/provenance_dag.py",8332,"ae966054e98e7fceaee2b89630af0ea2c84164eec0397fdefc7c7ad7778289a6"],["portable_lattice/l07/foreign_key_audit.py",5004,"38e610a730148306577e502015fc400eda5f2a4f2f3d9e866e4a22c81e3fbc17"]]
G4="portable_lattice/l17/declared-path-evidence-contract/path_contract.py";G="portable_lattice/l17/relationship-path-integrity/relationship_path_integrity.py"
LIMIT=2*1048576+4096;OUTPUT=262144
CLASSES=("all_checked_pass","failure_only","unreviewed_only","failure_and_unreviewed")
STAT={"checked_pass":0,"checked_fail":1,"unreviewed":2}
SUPPORT=("known","possible_only","excluded")
TRANSITIONS={("met","met"):"stable_met",("not_met","not_met"):"stable_not_met",("withheld","withheld"):"stable_withheld",("met","not_met"):"definite_regression",("not_met","met"):"definite_recovery",("met","withheld"):"became_withheld_from_met",("not_met","withheld"):"became_withheld_from_not_met",("withheld","met"):"newly_met",("withheld","not_met"):"newly_not_met"}
class PinError(ValueError):pass
def need(v):
    if not v:raise ValueError("INVALID_DECLARED_PATH_PROGRESSION")
def exact(v,ks):need(type(v) is dict and set(v)==set(ks))
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(x):return sha(canon(x))
def pairs(xs):
    d={}
    for k,v in xs:need(k not in d);d[k]=v
    return d
def integer(s):need(len(s)<=17 and s!="-0");return int(s)
def real(s):need(len(s)<=512);v=float(s);need(math.isfinite(v));return v
def bad(_):raise ValueError("INVALID_NUMBER")
def parse(b):return json.loads(b.decode("utf-8","strict"),object_pairs_hook=pairs,parse_int=integer,parse_float=real,parse_constant=bad)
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
def actual(root,entry,q,h,cap,includes_lf):
    need(entry in (G4,G) and type(h) is str and re.fullmatch("[0-9a-f]{64}",h) is not None)
    raw=canon(q);need(len(raw)<=cap)
    p=subprocess.run([sys.executable,"-I","-B",str(root/entry)],input=raw,cwd=root,env={"PATH":os.defpath,"LC_ALL":"C","TZ":"UTC"},capture_output=True,timeout=180)
    need(p.returncode==0 and not p.stderr and len(p.stdout)<=OUTPUT)
    v=parse(p.stdout);need(canon(v)+b"\n"==p.stdout and sha(p.stdout if includes_lf else p.stdout[:-1])==h);return v
def triple(z):return tuple(z[k] for k in ("parent_dataset_id","step_id","child_dataset_id"))
def static(g):
    d=g["graph"];ds=sorted((x["dataset_id"],x["kind"]) for x in d["datasets"])
    steps=sorted((x["step_id"],tuple(sorted(x["inputs"])),tuple(sorted(x["outputs"]))) for x in d["steps"])
    return (ds,steps,g["source_dataset_id"],g["target_dataset_id"],g["row_digest_domain"])
def evidence(g,v):
    need(v["schema"]=="pocket.lattice.l17.relationship_path_integrity.v1" and v["input_sha256"]==digest(g) and v["source_dataset_id"]==g["source_dataset_id"] and v["target_dataset_id"]==g["target_dataset_id"] and v["row_digest_domain"]==g["row_digest_domain"])
    need(all(v[k] is False for k in ("graph_modified","source_truth_verified","actual_lineage_verified","raw_rows_disclosed","actual_execution_performed")))
    out={triple(x):x["path_status"] for x in v["transition_statuses"]};need(len(out)==len(v["transition_statuses"])==v["transition_count"] and all(s in STAT for s in out.values()))
    return out
def rational(v):return None if v is None else dict(numerator=str(v.numerator),denominator=str(v.denominator))
def ratio(n,d):return rational(Fraction(n,d)) if d else None
def clause(lo,hi,n,p):
    need(0<=lo<=hi<=n);a,b=p["numerator"],p["denominator"]
    st="withheld" if not n else "met" if lo*b>=n*a else "not_met" if hi*b<n*a else "withheld"
    return dict(known_count=str(lo),evidence_ceiling_count=str(hi),known_fraction=ratio(lo,n),evidence_ceiling_fraction=ratio(hi,n),disposition=st)
def graph_dp(st,names,ss,ts):
    ds,steps,s,t,_=st;ids={i for i,_ in ds};adj={x:[] for x in ids};incoming=collections.Counter()
    edges={(p,k,c) for k,ins,outs in steps for p in ins for c in outs}
    need(set(ss)==set(ts)==edges and set(names)<=edges and len(edges)<=128)
    for p,k,c in sorted(edges):adj[p].append((p,k,c));incoming[c]+=1
    queue=[i for i in ids if incoming[i]==0];heapq.heapify(queue);order=[]
    while queue:
        x=heapq.heappop(queue);order.append(x)
        for a,k,b in adj[x]:
            incoming[b]-=1
            if incoming[b]==0:heapq.heappush(queue,b)
    need(len(order)==len(ids))
    bmap={v:1<<i for i,v in enumerate(names)};states={x:collections.Counter() for x in ids};states[s][0,0,0]=1
    prefix=collections.Counter({s:1});suffix=collections.Counter({t:1})
    for x in order:
        need(len(states[x])<=256)
        if x==t:continue
        for edge in adj[x]:
            b=edge[2];prefix[b]+=prefix[x]
            for (m,l,r),n in states[x].items():states[b][m|bmap.get(edge,0),l|STAT[ss[edge]],r|STAT[ts[edge]]]+=n
    for x in reversed(order):
        if x!=t:suffix[x]=sum(suffix[e[2]] for e in adj[x])
    found=states[t];n=sum(found.values());need(n==prefix[t]==suffix[s])
    struct=[sum(v for (m,_,_),v in found.items() if m&(1<<i)) for i in range(len(names))]
    need(all(z==(prefix[e[0]]*suffix[e[2]] if e[0]!=t else 0) for z,e in zip(struct,names)))
    return found,n,struct
def grade(mask,quality,statuses,which):
    if which=="all_checked_pass":return "known" if quality==0 else "possible_only" if quality==2 else "excluded"
    if which=="any_nominated_check":
        x={s for i,s in enumerate(statuses) if mask&(1<<i)}
        return "known" if "checked_pass" in x else "possible_only" if "unreviewed" in x else "excluded"
    i=which
    if not mask&(1<<i):return "excluded"
    return "known" if statuses[i]=="checked_pass" else "possible_only" if statuses[i]=="unreviewed" else "excluded"
def marginal(found,axis):
    a=collections.Counter()
    for key,n in found.items():a[key[0],key[axis]]+=n
    paths={k:str(sum(n for (m,c),n in a.items() if c==i)) for i,k in enumerate(CLASSES)}
    part=[dict(nomination_mask=m,graph_evidence_class=CLASSES[c],path_count=str(n)) for (m,c),n in sorted(a.items()) if n]
    return paths,part
def outcome(x):return "not_met" if "not_met" in x else "withheld" if "withheld" in x else "met"
def verify_contract(q,r,g,found,axis,struct,statuses,n):
    need(r["schema"]=="pocket.lattice.l17.declared_path_evidence_contract.v1" and r["request_sha256"]==digest(q) and r["graph_receipt_sha256"]==q["graph_receipt_sha256"] and r["declared_path_count"]==str(n) and r["no_declared_path"]== (not n))
    need(all(r[k] is False for k in ("actual_lineage_verified","authorization_granted","route_selected","action_performed","raw_ids_emitted")))
    paths,part=marginal(found,axis);need(paths==r["graph_path_counts"]==g["path_counts"] and part==r["anonymous_path_mask_partition"] and g["all_declared_path_count"]==str(n))
    policies=[q["min_all_checked_pass_fraction"],q["min_any_nominated_checked_pass_fraction"]]+[z["min_traversal_fraction"] for z in q["nominations"]]
    kinds=["all_checked_pass","any_nominated_check"]+list(range(len(struct)))
    need(len(r["nominations"])==len(struct))
    outcomes=[]
    for i,(w,p) in enumerate(zip(kinds,policies)):
        co=collections.Counter()
        for z,v in found.items():co[grade(z[0],z[axis],statuses,w)]+=v
        x=clause(co["known"],co["known"]+co["possible_only"],n,p);outcomes.append(x)
        if i<2:need(r[w]==x)
        else:
            j=i-2
            need(r["nominations"][j]==dict(nomination_ordinal=j+1,check_status=statuses[j],structural_path_count=str(struct[j]),structural_fraction=ratio(struct[j],n),**x))
    need(r["overall_disposition"]==outcome([x["disposition"] for x in outcomes]))
    return kinds,outcomes
def audit(v):
    exact(v,("before","after"))
    for x in v.values():exact(x,("request","stdout_sha256"))
    a,b=v["before"]["request"],v["after"]["request"];ag,bg=a["graph_request"],b["graph_request"]
    need(all(canon(a[k])==canon(b[k]) for k in ("nominations","min_all_checked_pass_fraction","min_any_nominated_checked_pass_fraction")))
    st=static(ag);need(st==static(bg))
    shared_a={triple(x):(x["parent_keys"],x["child_keys"]) for x in ag["relationships"]};shared_b={triple(x):(x["parent_keys"],x["child_keys"]) for x in bg["relationships"]}
    need(all(canon(shared_a[k])==canon(shared_b[k]) for k in set(shared_a)&set(shared_b)))
    held=pinned()
    with tempfile.TemporaryDirectory(prefix="l17-evidence-progression-") as td:
        root=Path(td)
        for rel,buf in held:
            p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(buf)
        ar=actual(root,G4,a,v["before"]["stdout_sha256"],1048576,True);br=actual(root,G4,b,v["after"]["stdout_sha256"],1048576,True)
        av=actual(root,G,ag,a["graph_receipt_sha256"],524288,False);bv=actual(root,G,bg,b["graph_receipt_sha256"],524288,False)
        for rel,buf in held:need((root/rel).read_bytes()==buf)
    ss,ts=evidence(ag,av),evidence(bg,bv);names=[triple(z) for z in a["nominations"]]
    found,n,struct=graph_dp(st,names,ss,ts)
    sb=[ss[x] for x in names];sa=[ts[x] for x in names]
    kinds,x=verify_contract(a,ar,av,found,1,struct,sb,n);k2,y=verify_contract(b,br,bv,found,2,struct,sa,n);need(kinds==k2)
    class_matrix=collections.Counter()
    for (m,l,r),v0 in found.items():class_matrix[CLASSES[l],CLASSES[r]]+=v0
    out=[]
    for i,(w,left,right) in enumerate(zip(kinds,x,y)):
        co=collections.Counter()
        for (m,l,r),v0 in found.items():co[grade(m,l,sb,w),grade(m,r,sa,w)]+=v0
        need(sum(co.values())==n)
        for side,axis in ((left,0),(right,1)):
            k=sum(n0 for z,n0 in co.items() if z[axis]=="known");p=sum(n0 for z,n0 in co.items() if z[axis]=="possible_only")
            need(str(k)==side["known_count"] and str(k+p)==side["evidence_ceiling_count"])
        d0=int(right["known_count"])-int(left["known_count"]);d1=int(right["evidence_ceiling_count"])-int(left["evidence_ceiling_count"])
        rec=dict(clause=w if type(w) is str else "individual_nomination",before=left,after=right,transition=TRANSITIONS[left["disposition"],right["disposition"]],known_count_delta=str(d0),evidence_ceiling_count_delta=str(d1),known_fraction_delta=ratio(d0,n),evidence_ceiling_fraction_delta=ratio(d1,n),support_transition_matrix={l:{r:str(co[l,r]) for r in SUPPORT} for l in SUPPORT})
        if type(w) is int:rec.update(nomination_ordinal=w+1,structural_path_count=str(struct[w]),before_check_status=sb[w],after_check_status=sa[w])
        out.append(rec)
    need(sum(class_matrix.values())==n)
    return dict(schema="pocket.lattice.l17.declared_path_evidence_progression.v1",request_sha256=digest(v),before_stdout_sha256=v["before"]["stdout_sha256"],after_stdout_sha256=v["after"]["stdout_sha256"],before_graph_receipt_sha256=a["graph_receipt_sha256"],after_graph_receipt_sha256=b["graph_receipt_sha256"],declared_path_count=str(n),no_declared_path=not n,graph_evidence_transition_matrix={l:{r:str(class_matrix[l,r]) for r in CLASSES} for l in CLASSES},clauses=out,before_disposition=ar["overall_disposition"],after_disposition=br["overall_disposition"],overall_transition=TRANSITIONS[ar["overall_disposition"],br["overall_disposition"]],scope="Common literal declared syntactic path universe and explicit unchanged nomination thresholds only. Known/possible-only/excluded mathematical evidence counts, not inferred actual topology, actual lineage, physical identity, route choice, authorization or action.",actual_lineage_verified=False,source_authenticity_verified=False,physical_identity_inferred=False,route_selected=False,authorization_granted=False,action_performed=False,raw_ids_emitted=False)
def main():
    try:
        need(len(sys.argv)==1);raw=sys.stdin.buffer.read(LIMIT+1);need(len(raw)<=LIMIT);v=parse(raw);need(len(canon(v))<=LIMIT)
        out=canon(audit(v))+b"\n";need(len(out)<=OUTPUT);sys.stdout.buffer.write(out);return 0
    except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,IndexError,AttributeError,RecursionError,OverflowError,OSError,subprocess.SubprocessError):print('{"error":"INVALID_DECLARED_PATH_PROGRESSION"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
