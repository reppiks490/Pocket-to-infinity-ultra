"""Exact bounded group-lock graph partition and declared dependency impact."""
from collections import deque
import hashlib
from itertools import combinations
import json
from pathlib import Path
import sys
import types

PIN="3896aa041aad416c8389b14b11b05bc784e1af60572fe972a670021195221e59"
PIN_BYTES=5953
def _reviewed():
    path=Path(__file__).resolve().parent.parent/"group_split.py"
    try:
        with path.open("rb") as f:source=f.read(PIN_BYTES+1)
    except OSError:raise ValueError("reviewed_dependency_mismatch") from None
    if len(source)!=PIN_BYTES or hashlib.sha256(source).hexdigest()!=PIN:
        raise ValueError("reviewed_dependency_mismatch")
    mod=types.ModuleType("_l11_fixed_reviewed_group_split");mod.__file__=str(path)
    exec(compile(source,str(path),"exec",dont_inherit=True),mod.__dict__)
    return mod
try:group_split=_reviewed()
except ValueError:
    if __name__=="__main__":
        print('{"error":{"code":"DEPENDENCY_MISMATCH","message":"Exact reviewed L11 dependency required."}}',file=sys.stderr);raise SystemExit(2)
    raise

MAX_GROUPS=256
MAX_ROWS=2000
MAX_EDGES=2048
MAX_PARTITIONS=8
MAX_INPUT=4*1024*1024
MAX_OUTPUT=8*1024*1024
def _check(c):
    if not c:raise ValueError("invalid dependency-lock request")
def _canon(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode("ascii")
def _hash(v):return hashlib.sha256(_canon(v)).hexdigest()
def _cid(members):
    if len(members)==1:return members[0]
    return "component-sha256:"+hashlib.sha256(b"pocket-lattice-l11-lock-component-v1\0"+json.dumps(members,ensure_ascii=False,separators=(",",":")).encode("utf-8")).hexdigest()

def _graph(groups,edges):
    _check(type(edges) is list and len(edges)<=MAX_EDGES)
    parent={g:g for g in groups};adj={g:set() for g in groups}
    def find(x):
        while parent[x]!=x:
            parent[x]=parent[parent[x]];x=parent[x]
        return x
    declared=set()
    for e in edges:
        _check(type(e) is dict and e.keys()=={"left","right"})
        a,b=group_split._string(e["left"]),group_split._string(e["right"])
        _check(a in groups and b in groups and a!=b)
        pair=tuple(sorted((a,b)));_check(pair not in declared);declared.add(pair)
        adj[a].add(b);adj[b].add(a)
        x,y=find(a),find(b)
        if x!=y:parent[max(x,y)]=min(x,y)
    comps={}
    for g in sorted(groups):comps.setdefault(find(g),[]).append(g)
    member_sets=sorted(comps.values())
    canonical={}
    for members in member_sets:
        cid=_cid(members)
        # Never silently alias an original group to a multi-group component.
        _check(cid not in canonical and (len(members)==1 or cid not in groups))
        canonical[cid]=members
    return canonical,{k:sorted(v) for k,v in adj.items()},declared

def _shortest(adj,starts,ends):
    # Sorted multi-source BFS: shortest edge count, then lexical path tie-break.
    queue=deque((s,) for s in sorted(starts));seen=set(starts)
    while queue:
        path=queue.popleft()
        if path[-1] in ends:return list(path)
        for n in adj[path[-1]]:
            if n not in seen:seen.add(n);queue.append(path+(n,))
    raise RuntimeError("component connectivity invariant")

def _evaluate(records,salt,partitions,groups,edges,legacy):
    comps,adj,declared=_graph(groups,edges)
    group_to_component={g:cid for cid,members in comps.items() for g in members}
    transformed=[dict(record_id=r["record_id"],group_id=group_to_component[r["group_id"]]) for r in records]
    manifest=group_split.split(transformed,salt,partitions)
    chosen={r["group_id"]:r["partition"] for r in manifest["groups"]}
    # Map back to original literal group IDs, never mutate supplied rows.
    assignments=[dict(**r,partition=chosen[group_to_component[r["group_id"]]]) for r in records]
    components=[]
    for cid,members in sorted(comps.items(),key=lambda x:x[1]):
        labels=sorted(set().union(*(legacy[g] for g in members)))
        witnesses=[]
        for a,b in combinations(labels,2):
            starts={g for g in members if a in legacy[g]};ends={g for g in members if b in legacy[g]}
            path=_shortest(adj,starts,ends)
            if any(y not in adj[x] for x,y in zip(path,path[1:])):raise RuntimeError("path witness invariant")
            witnesses.append(dict(partitions=[a,b],group_path=path,edge_count=len(path)-1))
        components.append(dict(component_id=cid,members=members,partition=chosen[cid],
                               legacy_partitions=labels,legacy_cross_partition_witnesses=witnesses,
                               legacy_declared_component_cross_split=len(labels)>1))
    edge_cross=[dict(left=a,right=b) for a,b in sorted(declared) if len(legacy[a]|legacy[b])>1]
    report=dict(component_count=len(comps),edge_count=len(declared),components=components,
                record_assignments=assignments,legacy_cross_split_component_count=sum(c["legacy_declared_component_cross_split"] for c in components),
                declared_cross_split_edges=edge_cross,edge_set_sha256=_hash(sorted(declared)),
                pinned_component_manifest_sha256=_hash(manifest))
    return report,comps,group_to_component,declared

def audit(q):
    required={"records","salt","partitions","edges_before","edges_after"}
    _check(type(q) is dict and q.keys() in (required,required|{"legacy_assignments"}))
    records=q["records"];_check(type(records) is list and len(records)<=MAX_ROWS)
    rows=group_split._rows(records,{"record_id","group_id"})
    records=[rows[r] for r in sorted(rows)]
    groups={r["group_id"] for r in records};_check(len(groups)<=MAX_GROUPS)
    parts=q["partitions"];_check(type(parts) is list and 1<=len(parts)<=MAX_PARTITIONS)
    salt=q["salt"]
    if "legacy_assignments" in q:
        supplied=q["legacy_assignments"];_check(type(supplied) is list and len(supplied)<=MAX_ROWS)
        original=group_split.split(records,salt,parts,supplied)
        diagnostics=original["audit"]
        _check(not (diagnostics["missing_record_ids"] or diagnostics["unknown_record_ids"] or diagnostics["wrong_group_record_ids"]))
        legacy_rows=supplied;origin="caller_supplied_complete_legacy_assignments"
    else:
        original=group_split.split(records,salt,parts)
        legacy_rows=original["assignments"];origin="derived_original_group_manifest"
    legacy={g:set() for g in groups}
    for r in legacy_rows:legacy[r["group_id"]].add(r["partition"])
    if any(not x for x in legacy.values()):raise RuntimeError("legacy assignment conservation")
    before,bc,bmap,bedges=_evaluate(records,salt,parts,groups,q["edges_before"],legacy)
    after,ac,amap,aedges=_evaluate(records,salt,parts,groups,q["edges_after"],legacy)
    merges=[]
    for cid,members in sorted(ac.items(),key=lambda x:x[1]):
        prev=sorted({bmap[g] for g in members})
        if len(prev)>1:merges.append(dict(after_component_id=cid,before_component_ids=prev,members=members))
    splits=[]
    for cid,members in sorted(bc.items(),key=lambda x:x[1]):
        nxt=sorted({amap[g] for g in members})
        if len(nxt)>1:splits.append(dict(before_component_id=cid,after_component_ids=nxt,members=members))
    old={r["record_id"]:r["partition"] for r in before["record_assignments"]}
    new={r["record_id"]:r["partition"] for r in after["record_assignments"]}
    return dict(schema="pocket.lattice.l11.dependency_locked_split.v1",
                scope="explicit supplied undirected group dependencies only; no inferred relationships",
                legacy_origin=origin,legacy_intragroup_split_ids=sorted(g for g in groups if len(legacy[g])>1),
                original_group_manifest_sha256=_hash(original),before=before,after=after,
                impact=dict(merged_after_components=merges,split_before_components=splits,
                            added_declared_edges=[list(e) for e in sorted(aedges-bedges)],
                            removed_declared_edges=[list(e) for e in sorted(bedges-aedges)],
                            changed_record_ids=sorted(r for r in old if old[r]!=new[r]),
                            changed_record_count=sum(old[r]!=new[r] for r in old)),
                record_count=len(records),declared_group_count=len(groups),
                actual_partition_change_performed=False,training_performed=False,
                identity_inferred=False,statistical_independence_verified=False)

def run(raw):
    _check(type(raw) is bytes and len(raw)<=MAX_INPUT)
    return audit(json.loads(raw.decode("utf-8","strict"),object_pairs_hook=group_split._object,
                            parse_int=group_split._int,parse_float=group_split._forbidden,parse_constant=group_split._forbidden))
def main():
    try:
        out=_canon(run(sys.stdin.buffer.read(MAX_INPUT+1)));_check(len(out)<=MAX_OUTPUT)
    except (ValueError,TypeError,RecursionError,OverflowError):
        print('{"error":{"code":"INVALID_INPUT","message":"Expected a bounded explicit dependency-lock split request."}}',file=sys.stderr);return 2
    sys.stdout.buffer.write(out+b"\n");return 0
if __name__=="__main__":raise SystemExit(main())
