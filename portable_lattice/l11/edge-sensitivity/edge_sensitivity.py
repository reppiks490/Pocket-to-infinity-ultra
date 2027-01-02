"""Fixed hypothetical single-edge sensitivity of declared dependency-locked partitions."""
import hashlib,json,sys,types
from collections import Counter,deque
from pathlib import Path
BASE=Path(__file__).resolve().parent.parent
A_PIN="8c9da8b639fce310faf91f329618743efe884819455827c67b1ba34d9479f0b9"
ROOT_PIN="3896aa041aad416c8389b14b11b05bc784e1af60572fe972a670021195221e59"
MAX_INPUT=4*1024*1024
MAX_OUTPUT=8*1024*1024
MAX_NOMINATIONS=16
def pin(path,length,sha):
    with path.open("rb") as f:b=f.read(length+1)
    if len(b)!=length or hashlib.sha256(b).hexdigest()!=sha:raise ValueError()
    return b
a_path=BASE/"dependency-locked-split"/"dependency_locked.py"
try:
    r=pin(BASE/"group_split.py",5953,ROOT_PIN)
    b=pin(a_path,9128,A_PIN)
except (OSError,ValueError):
    print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);raise SystemExit(2)
a=types.ModuleType("reviewed_dependency_locked");a.__file__=str(a_path)
exec(compile(b,str(a_path),"exec",dont_inherit=True),a.__dict__)
del r,b
def check(ok):
    if not ok:raise ValueError("INVALID_INPUT")
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def digest(x):return hashlib.sha256(canon(x)).hexdigest()
def pair(e):
    check(type(e) is dict and set(e)=={"left","right"})
    u,v=(a.group_split._string(e[x]) for x in ("left","right"));check(u!=v)
    return tuple(sorted((u,v)))
def edge(e):return dict(left=e[0],right=e[1])
def paths(adj,start,omitted):
    prev={start:None};q=deque([start])
    while q:
        u=q.popleft()
        for v in adj[u]:
            if tuple(sorted((u,v)))==omitted:continue
            if v not in prev:prev[v]=u;q.append(v)
    return prev
def witness(prev,end):
    p=[end]
    while prev[p[-1]] is not None:p.append(prev[p[-1]])
    return list(reversed(p))
def snapshot(report,records):
    parts={};components={};members={}
    for c in report["components"]:
        cid=c["component_id"];check(cid not in components)
        components[cid]=c
        for g in c["members"]:
            check(g not in members);members[g]=cid;parts[g]=c["partition"]
    check(set(members)==set(records.values()))
    assigned={}
    for row in report["record_assignments"]:
        rid=row["record_id"];g=row["group_id"]
        check(rid not in assigned and records.get(rid)==g and parts[g]==row["partition"])
        assigned[rid]=row["partition"]
    check(set(assigned)==set(records) and len(components)==report["component_count"])
    return members,parts,components,assigned
def audit(req):
    check(type(req) is dict and set(req)=={"records","salt","partitions","edges","nominated_edges"})
    nominations=req["nominated_edges"]
    check(type(nominations) is list and len(nominations)<=MAX_NOMINATIONS)
    nominees=[pair(x) for x in nominations];check(len(nominees)==len(set(nominees)))
    common={k:req[k] for k in ("records","salt","partitions")}
    # Baseline actual pinned A validates declared graph/config and fixed record IDs.
    baseline=a.audit(dict(**common,edges_before=req["edges"],edges_after=req["edges"]))
    check(canon(baseline["before"])==canon(baseline["after"]))
    records={r["record_id"]:r["group_id"] for r in req["records"]}
    counts=Counter(records.values())
    bm,bp,bc,br=snapshot(baseline["before"],records)
    edges={pair(x) for x in req["edges"]};check(set(nominees)<=edges)
    adj={g:[] for g in counts}
    for u,v in edges:adj[u].append(v);adj[v].append(u)
    for n in adj:adj[n].sort()
    out=[]
    for e in sorted(nominees):
        remaining=sorted(edges-{e})
        # Omit each edge from ORIGINAL supplied graph separately, no cumulative
        # scenario or modification, no input-selected dispatch.
        proof=a.audit(dict(**common,edges_before=req["edges"],edges_after=[edge(x) for x in remaining]))
        check(canon(proof["before"])==canon(baseline["before"]) and proof["original_group_manifest_sha256"]==baseline["original_group_manifest_sha256"])
        impact=proof["impact"]
        check(impact["removed_declared_edges"]==[list(e)] and impact["added_declared_edges"]==[] and impact["merged_after_components"]==[])
        am,ap,ac,ar=snapshot(proof["after"],records)
        u,v=e;prev=paths(adj,u,e);alternate=witness(prev,v) if v in prev else None
        bridge=alternate is None
        original=bc[bm[u]];check(bm[u]==bm[v])
        original_members=set(original["members"])
        fragments=[]
        if bridge:
            left=set(prev);right=set(paths(adj,v,e))
            check(not left&right and left|right==original_members)
            cids={am[u],am[v]};check(len(cids)==2)
            check({tuple(sorted(left)),tuple(sorted(right))}=={tuple(ac[c]["members"]) for c in cids})
            check(len(impact["split_before_components"])==1)
            split=impact["split_before_components"][0]
            check(split["before_component_id"]==bm[u] and set(split["after_component_ids"])==cids and set(split["members"])==original_members)
            check(len(ac)==len(bc)+1)
            for c in sorted(cids,key=lambda x:ac[x]["members"]):
                comp=ac[c];fragments.append(dict(component_id=c,members=comp["members"],group_count=len(comp["members"]),record_count=sum(counts[g] for g in comp["members"]),partition=comp["partition"]))
        else:
            check(not impact["split_before_components"] and len(ac)==len(bc))
            check(set(prev)==original_members and all(tuple(sorted((x,y))) in edges-{e} for x,y in zip(alternate,alternate[1:])))
        changed={g for g in bm if bm[g]!=am[g]};moved={g for g in bp if bp[g]!=ap[g]}
        check(changed==(original_members if bridge else set()) and moved<=changed)
        changed_records={rid for rid,g in records.items() if g in moved}
        check(changed_records=={rid for rid in br if br[rid]!=ar[rid]} and set(impact["changed_record_ids"])==changed_records and impact["changed_record_count"]==len(changed_records))
        rows=[dict(group_id=g,record_count=counts[g],before_component_id=bm[g],after_component_id=am[g],
                   before_partition=bp[g],after_partition=ap[g],partition_changed=g in moved) for g in sorted(changed)]
        out.append(dict(edge=edge(e),classification="bridge" if bridge else "nonbridge",alternate_path=alternate,
                        alternate_distance_edges=None if alternate is None else len(alternate)-1,
                        original_component_id=bm[u],original_component_group_count=len(original_members),
                        original_component_record_count=sum(counts[g] for g in original_members),fragments=fragments,
                        changed_component_group_count=len(changed),changed_component_record_count=sum(counts[g] for g in changed),
                        changed_partition_group_count=len(moved),changed_partition_record_count=len(changed_records),
                        changed_component_same_partition_group_count=len(changed-moved),
                        changed_component_same_partition_record_count=sum(counts[g] for g in changed-moved),
                        group_changes=rows,pinned_a_receipt_sha256=digest(proof)))
    result=dict(schema="pocket.lattice.l11.edge_sensitivity.v1",
                scope="Independent hypothetical omissions of explicitly nominated existing declared edges; no actual removals, recommendation, inference, training, or statistical independence.",
                reviewed_a_sha256=A_PIN,reviewed_root_sha256=ROOT_PIN,
                baseline_a_receipt_sha256=digest(baseline),baseline_edge_sha256=baseline["before"]["edge_set_sha256"],
                baseline_component_count=len(bc),record_count=len(records),group_count=len(counts),
                nomination_count=len(out),scenarios=out,actual_edge_removal_performed=False,actual_partition_change_performed=False)
    check(len(canon(result))<=MAX_OUTPUT)
    return result
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT+1);check(len(raw)<=MAX_INPUT)
        req=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=a.group_split._object,
                       parse_int=a.group_split._int,parse_float=a.group_split._forbidden,parse_constant=a.group_split._forbidden)
        res=audit(req);sys.stdout.buffer.write(canon(res)+b"\n");return 0
    except (ValueError,TypeError,RuntimeError,KeyError,RecursionError,OverflowError):
        print('{"error":"INVALID_INPUT"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
