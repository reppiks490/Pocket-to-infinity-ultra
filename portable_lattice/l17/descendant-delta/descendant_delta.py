"""Fixed synthetic comparison of declared producer descendants in two valid DAGs."""
import hashlib,json,sys,types
from collections import deque
from pathlib import Path
BASE=Path(__file__).resolve().parent.parent
A_PIN="37f20be9220487cfa24211cffe968e4cd05a82abd2b0cee66cb93e190fcd0d3d"
ROOT_PIN="ae966054e98e7fceaee2b89630af0ea2c84164eec0397fdefc7c7ad7778289a6"
def pin(path,length,sha):
    with path.open("rb") as f:data=f.read(length+1)
    if len(data)!=length or hashlib.sha256(data).hexdigest()!=sha:raise ValueError()
    return data
a_path=BASE/"graph-delta"/"graph_delta.py"
try:
    root_bytes=pin(BASE/"provenance_dag.py",8332,ROOT_PIN)
    a_bytes=pin(a_path,7046,A_PIN)
except (OSError,ValueError):
    print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);raise SystemExit(2)
# A's own fixed loader independently verifies root bytes before compiling them.
a=types.ModuleType("reviewed_graph_delta");a.__file__=str(a_path)
exec(compile(a_bytes,str(a_path),"exec",dont_inherit=True),a.__dict__)
del a_bytes,root_bytes
MAX_BYTES=524288
MAX_PRODUCERS=16
MAX_WITNESS_NODES=50000
MAX_OUTPUT=4*1024*1024
def invalid():raise ValueError("INVALID_INPUT")
def node(k):return {"type":k[0],"id":k[1]}
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)
def graph_objects(g):
    # Caller graph is already validated by actual A.audit. Typed IDs are distinct.
    ds={d["dataset_id"]:d["sha256"] for d in g["datasets"]}
    st={s["step_id"] for s in g["steps"]}
    adj={("dataset",i):[] for i in ds}
    adj.update({("step",i):[] for i in st})
    for s in g["steps"]:
        u=("step",s["step_id"])
        for i in s["inputs"]:adj[("dataset",i)].append(u)
        for i in s["outputs"]:adj[u].append(("dataset",i))
    for neighbors in adj.values():neighbors.sort()
    return ds,st,adj
def closure(s,adj,budget):
    root=("step",s)
    if root not in adj:return "absent",{}
    prev={root:None}; q=deque([root])
    while q:
        u=q.popleft()
        for v in adj[u]:
            if v not in prev:prev[v]=u;q.append(v)
    out={}
    for k in sorted(set(prev)-{root}):
        path=[k]
        while path[-1]!=root:path.append(prev[path[-1]])
        path.reverse()
        budget[0]+=len(path)
        if budget[0]>MAX_WITNESS_NODES:invalid()
        out[k]=dict(path=[node(n) for n in path],distance_edges=len(path)-1,
                    edge_roles=["input" if v[0]=="dataset" else "output" for v in path[:-1]])
    return "present",out
def audit(req):
    if type(req) is not dict or set(req)!={"before","after","changed_producer_ids"}:invalid()
    ids=req["changed_producer_ids"]
    if type(ids) is not list or len(ids)>MAX_PRODUCERS:invalid()
    ids=[a.old._id(i) for i in ids]
    if len(ids)!=len(set(ids)):invalid()
    # Actual fixed original A audit (zero reverse targets) qualifies both supplied graphs
    # and emits canonical graph identities and independently conserved graph deltas.
    proof=a.audit(dict(before=req["before"],after=req["after"],targets=[]))
    bd,bs,badj=graph_objects(req["before"]);ad,ass,aadj=graph_objects(req["after"])
    if any(i not in bs|ass for i in ids):invalid()
    if len(badj)!=proof["nodes"]["before_count"] or len(aadj)!=proof["nodes"]["after_count"]:invalid()
    if sum(map(len,badj.values()))!=proof["edges"]["before_count"] or sum(map(len,aadj.values()))!=proof["edges"]["after_count"]:invalid()
    out=[];budget=[0]
    kinds=("newly_reachable","removed_reachability","retained_witness_changed","retained_witness_unchanged")
    for i in sorted(ids):
        bstatus,b=closure(i,badj,budget);astatus,c=closure(i,aadj,budget)
        counts=dict.fromkeys(kinds,0);rows=[]
        for k in sorted(set(b)|set(c)):
            p,q=b.get(k),c.get(k)
            transition=kinds[0] if p is None else kinds[1] if q is None else kinds[2] if p!=q else kinds[3]
            counts[transition]+=1
            typ,did=k
            digest_changed=bd[did]!=ad[did] if typ=="dataset" and did in bd and did in ad else None
            rows.append(dict(node=node(k),transition=transition,before=p,after=q,
                             claimed_digest_changed=digest_changed))
        if (sum(counts.values())!=len(rows) or
            len(b)!=counts[kinds[1]]+counts[kinds[2]]+counts[kinds[3]] or
            len(c)!=counts[kinds[0]]+counts[kinds[2]]+counts[kinds[3]]):invalid()
        out.append(dict(producer_id=i,before_status=bstatus,after_status=astatus,
                        before_descendants=len(b),after_descendants=len(c),counts=counts,descendants=rows))
    result=dict(schema="pocket.lattice.l17.descendant_delta.v1",
                scope="Declared two-snapshot graph reachability only; nominated producers are caller supplied, not inferred changes. No source truth, completeness, invalidation, or execution.",
                reviewed_graph_delta_sha256=A_PIN,reviewed_provenance_sha256=ROOT_PIN,
                before_claims_sha256=proof["before_claims_sha256"],after_claims_sha256=proof["after_claims_sha256"],
                graph_delta_nodes=proof["nodes"],graph_delta_edges=proof["edges"],
                producers=out,witness_nodes_total=budget[0])
    if len(canon(result).encode("ascii"))>MAX_OUTPUT:invalid()
    return result
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES:invalid()
        req=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=a.old._object,parse_int=a.old._number,parse_float=a.old._number,parse_constant=a.old._number)
        result=audit(req)
    except a.InvalidGraph:
        print('{"error":"INVALID_GRAPH"}',file=sys.stderr);return 2
    except (ValueError,TypeError,UnicodeError,KeyError,RecursionError,OverflowError):
        print('{"error":"INVALID_INPUT"}',file=sys.stderr);return 2
    print(canon(result));return 0
if __name__=="__main__":raise SystemExit(main())
