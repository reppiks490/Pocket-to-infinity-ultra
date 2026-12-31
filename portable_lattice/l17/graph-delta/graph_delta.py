"""Fixed offline comparison of two valid declared typed DAGs and target ancestry."""
import hashlib,json,sys,types
from pathlib import Path
from collections import deque
DEPENDENCY=Path(__file__).resolve().parent.parent/"provenance_dag.py"
PIN="ae966054e98e7fceaee2b89630af0ea2c84164eec0397fdefc7c7ad7778289a6"
try:
    with DEPENDENCY.open("rb") as f:source=f.read(65537)
    if len(source)>65536 or hashlib.sha256(source).hexdigest()!=PIN:raise ValueError()
except (OSError,ValueError):
    print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);raise SystemExit(2)
old=types.ModuleType("reviewed_provenance_dag");old.__file__=str(DEPENDENCY)
exec(compile(source,str(DEPENDENCY),"exec",dont_inherit=True),old.__dict__)
del source
MAX_BYTES=524288
MAX_NODES=256
MAX_EDGES=1024
MAX_TARGETS=16
MAX_WITNESS_NODES=50000
MAX_OUTPUT=4*1024*1024
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)
def bad():raise ValueError("INVALID_INPUT")
class InvalidGraph(ValueError):pass
def node(n):return {"type":n[0],"id":n[1]}
def edge(e):return {"from":node(e[0]),"to":node(e[1]),"role":e[2]}
def edge_role(a,b):return "input" if a[0]=="dataset" else "output"
def qualify(g):
    if type(g) is not dict or set(g)!={"datasets","steps"}:bad()
    if any(type(g[k]) is not list or len(g[k])>MAX_NODES for k in ("datasets","steps")):bad()
    count=0
    for s in g["steps"]:
        if type(s) is not dict or set(s)!={"step_id","inputs","outputs"} or any(type(s[k]) is not list for k in ("inputs","outputs")):bad()
        count+=len(s["inputs"])+len(s["outputs"])
        if count>MAX_EDGES:bad()
    proof=old.audit(**g)
    if proof["valid"] is not True:raise InvalidGraph()
    ds={d["dataset_id"]:d for d in proof["dataset_claims"]}
    st={s["step_id"]:s for s in proof["step_claims"]}
    nodes={("dataset",i) for i in ds}|{("step",i) for i in st}
    edges={(("dataset",did),("step",sid),"input") for sid,s in st.items() for did in s["inputs"]}|{(("step",sid),("dataset",did),"output") for sid,s in st.items() for did in s["outputs"]}
    if len(edges)!=count or len(edges)!=proof["counts"]["known_edges"] or len(nodes)!=len(ds)+len(st):bad()
    rev={n:[] for n in nodes}
    for a,b,role in edges:
        if a not in nodes or b not in nodes or a[0]==b[0] or role!=edge_role(a,b):bad()
        rev[b].append(a)
    for x in rev.values():x.sort()
    topo={(n["type"],n["id"]):i for i,n in enumerate(proof["topological_order"])}
    if set(topo)!=nodes or any(topo[a]>=topo[b] for a,b,_ in edges):bad()
    return proof,ds,st,nodes,edges,rev
def producer(rev,i):
    return [x[1] for x in rev[("dataset",i)]]
def ancestry(target,nodes,edges,rev):
    if target not in nodes:return dict(status="absent",ancestors=[]),0
    next_hop={target:None};dist={target:0};q=deque([target])
    while q:
        current=q.popleft()
        for parent in rev[current]:
            if parent not in next_hop:
                next_hop[parent]=current;dist[parent]=dist[current]+1;q.append(parent)
    result=[];total=0
    for a in sorted(set(next_hop)-{target}):
        path=[a]
        while path[-1]!=target:
            p=next_hop[path[-1]]
            if p is None or p in path:bad()
            path.append(p)
        roles=[edge_role(u,v) for u,v in zip(path,path[1:])]
        if len(path)-1!=dist[a] or any((u,v,r) not in edges for u,v,r in zip(path,path[1:],roles)):bad()
        total+=len(path)
        if total>MAX_WITNESS_NODES:bad()
        result.append(dict(ancestor=node(a),distance_edges=dist[a],path=[node(n) for n in path],edge_roles=roles))
    return dict(status="present",ancestors=result),total
def audit(req):
    if type(req) is not dict or set(req)!={"before","after","targets"}:bad()
    B,bd,bs,bn,be,br=qualify(req["before"])
    A,ad,ass,an,ae,ar=qualify(req["after"])
    targets=req["targets"]
    if type(targets) is not list or len(targets)>MAX_TARGETS:bad()
    ts=[]
    for t in targets:
        if type(t) is not dict or set(t)!={"type","id"} or t["type"] not in ("dataset","step"):bad()
        q=t["type"],old._id(t["id"])
        if q in ts or q not in bn|an:bad()
        ts.append(q)
    ds=[]
    for i in sorted(set(bd)&set(ad)):
        b,a=bd[i],ad[i];bp,ap=producer(br,i),producer(ar,i)
        dc=b["sha256"]!=a["sha256"];kc=b["kind"]!=a["kind"];pc=bp!=ap
        if dc or kc or pc:
            ds.append(dict(dataset_id=i,digest_changed=dc,kind_changed=kc,producer_changed=pc,before={**b,"producer_step_ids":bp},after={**a,"producer_step_ids":ap}))
    ss=[]
    for i in sorted(set(bs)&set(ass)):
        b,a=bs[i],ass[i]
        if b!=a:ss.append(dict(step_id=i,inputs_changed=b["inputs"]!=a["inputs"],outputs_changed=b["outputs"]!=a["outputs"],before=b,after=a))
    target_rows=[];witness_total=0
    for t in sorted(ts):
        bl,k=ancestry(t,bn,be,br);al,j=ancestry(t,an,ae,ar);witness_total+=k+j
        if witness_total>MAX_WITNESS_NODES:bad()
        bmap={(w["ancestor"]["type"],w["ancestor"]["id"]):w for w in bl["ancestors"]}
        amap={(w["ancestor"]["type"],w["ancestor"]["id"]):w for w in al["ancestors"]}
        changes=[]
        for u in sorted(set(bmap)&set(amap)):
            b,a=bmap[u],amap[u]
            if b!=a:changes.append(dict(ancestor=node(u),before_distance_edges=b["distance_edges"],after_distance_edges=a["distance_edges"],path_changed=b["path"]!=a["path"]))
        target_rows.append(dict(target=node(t),before=bl,after=al,ancestors_added=[node(u) for u in sorted(set(amap)-set(bmap))],ancestors_removed=[node(u) for u in sorted(set(bmap)-set(amap))],common_ancestor_path_changes=changes))
    result=dict(schema="pocket.lattice.l17.graph_delta.v1",scope="Two supplied valid declared DAGs only; metadata and typed reachability, no execution, schedule, invalidation or source/digest truth.",graphs_valid=True,reviewed_source_sha256=PIN,before_claims_sha256=B["claims_sha256"],after_claims_sha256=A["claims_sha256"],nodes=dict(before_count=len(bn),after_count=len(an),unchanged_count=len(bn&an),added=[node(n) for n in sorted(an-bn)],removed=[node(n) for n in sorted(bn-an)]),edges=dict(before_count=len(be),after_count=len(ae),unchanged_count=len(be&ae),added=[edge(e) for e in sorted(ae-be)],removed=[edge(e) for e in sorted(be-ae)]),dataset_changes=ds,step_changes=ss,targets=target_rows,witness_nodes_total=witness_total)
    if len(canon(result).encode("ascii"))>MAX_OUTPUT:bad()
    return result
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES:bad()
        req=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=old._object,parse_int=old._number,parse_float=old._number,parse_constant=old._number)
        result=audit(req)
    except InvalidGraph:
        print('{"error":"INVALID_GRAPH"}',file=sys.stderr);return 2
    except (ValueError,TypeError,UnicodeError,KeyError,RecursionError,OverflowError):
        print('{"error":"INVALID_INPUT"}',file=sys.stderr);return 2
    print(canon(result));return 0
if __name__=="__main__":raise SystemExit(main())
