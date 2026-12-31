"""Exact mathematical unit-capacity directed edge-disjoint certificates on supplied typed DAGs."""
from collections import Counter,deque
import hashlib,json,sys,types
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS={'portable_lattice/l17/all-path-necessity/all_path.py': {'bytes': 7869, 'git_blob': '6d08dc7860b11c4534bcd62d27b379afac4dec6d', 'sha256': '3e3048665813ff63106f2968d59382972d0392d509e6f62cd595a3ee6bdd0f04'}, 'portable_lattice/l17/descendant-delta/descendant_delta.py': {'bytes': 5898, 'git_blob': '19e332327347e8fed378ecd37443af895aca222c', 'sha256': 'ccd8f01c8a700d0f36b790b14d28c24dc2f2ac97b997d02c656d7a38da7a5008'}, 'portable_lattice/l17/graph-delta/graph_delta.py': {'bytes': 7046, 'git_blob': 'd54172d7d44492f153a0f597fb670270d5eb2f68', 'sha256': '37f20be9220487cfa24211cffe968e4cd05a82abd2b0cee66cb93e190fcd0d3d'}, 'portable_lattice/l17/provenance_dag.py': {'bytes': 8332, 'git_blob': '6b6100c5eb0b08bcdd89bfd02e95250de1eddbe2', 'sha256': 'ae966054e98e7fceaee2b89630af0ea2c84164eec0397fdefc7c7ad7778289a6'}, 'portable_lattice/l17/shortest-redundancy/shortest_redundancy.py': {'bytes': 10280, 'git_blob': 'b59da95c783a50b5d90240666be140bb4d29de71', 'sha256': '86fb0c1cf9643165d63ea02edce74038236a16655911d0d536db5ea74037ec74'}}
class Refused(ValueError):pass
def bad(code="INVALID_INPUT"):raise Refused(code)
def need(x):
    if not x:bad("INVARIANT_FAILURE")
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)
def digest(v):return hashlib.sha256(canon(v).encode("ascii")).hexdigest()
buffers={}
try:
    for path,pin in PINS.items():
        f=ROOT/path
        if f.is_symlink():bad("DEPENDENCY_MISMATCH")
        with f.open("rb") as stream:b=stream.read(pin["bytes"]+1)
        if len(b)!=pin["bytes"] or hashlib.sha256(b).hexdigest()!=pin["sha256"]:bad("DEPENDENCY_MISMATCH")
        buffers[path]=b
except (OSError,Refused):
    print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);raise SystemExit(2)
path="portable_lattice/l17/all-path-necessity/all_path.py"
D=types.ModuleType("_reviewed_l17_all_path");D.__file__=str(ROOT/path)
exec(compile(buffers[path],D.__file__,"exec",dont_inherit=True),D.__dict__)
del buffers
def node(u):return dict(type=u[0],id=u[1])
def key(u):return u["type"],u["id"]
def edge(u,v):return dict(**{"from":node(u),"to":node(v)},role="input" if u[0]=="dataset" else "output")
def graph(g):
    ns={("dataset",r["dataset_id"]) for r in g["datasets"]}|{("step",r["step_id"]) for r in g["steps"]}
    es=set()
    for r in g["steps"]:
        u=("step",r["step_id"])
        es.update((("dataset",x),u) for x in r["inputs"]);es.update((u,("dataset",x)) for x in r["outputs"])
    need(len(ns)<=64 and len(es)<=128 and all(u in ns and v in ns and (v,u) not in es for u,v in es))
    return ns,es
def bfs(ns,es,flow,s):
    adj={u:set() for u in ns}
    for u,v in es:
        if (u,v) in flow:adj[v].add(u)
        else:adj[u].add(v)
    prev={s:None};q=deque([s])
    while q:
        u=q.popleft()
        for v in sorted(adj[u]):
            if v not in prev:prev[v]=u;q.append(v)
    return prev
def certificate(ns,es,s,t,d):
    status=d["status"];total=int(d["all_path_count"])
    if s not in ns or t not in ns:
        expected="both_absent" if s not in ns and t not in ns else "producer_absent" if s not in ns else "target_absent"
        need(status==expected and total==0)
        return dict(status=status,all_path_count=str(total),edge_disjoint_path_count="0",certificate=None)
    flow=set();k=0;reversals=0
    while True:
        prev=bfs(ns,es,flow,s)
        if t not in prev:break
        v=t
        while v!=s:
            u=prev[v]
            if (u,v) in es:
                need((u,v) not in flow);flow.add((u,v))
            else:
                need((v,u) in flow);flow.remove((v,u));reversals+=1
            v=u
        k+=1;need(k<=len(es))
    # Exact residual upper certificate on the WHOLE original graph, not
    # a path subset. No graph deletion: pure mathematical partition.
    S=set(prev);T=ns-S;cut={(u,v) for u,v in es if u in S and v in T}
    need(s in S and t in T and len(cut)==k)
    incoming=Counter(v for u,v in flow);outgoing=Counter(u for u,v in flow)
    need(all(outgoing[u]-incoming[u]==(k if u==s else -k if u==t else 0) for u in ns))
    # Actual D all-path set contains every used edge, exact edge typing.
    d_edges={(key(x["from"]),key(x["to"])) for x in d["edges"]}
    need(flow<=d_edges and (status=="reachable")==bool(k) and k<=total and (total>0)==bool(k))
    if k:
        mandatory=[x for x in d["edges"] if x["mandatory"]]
        need((k==1)==bool(mandatory))
    left=set(flow);paths=[];used=set()
    for _ in range(k):
        current=s;path=[s]
        while current!=t:
            choices=sorted(v for u,v in left if u==current)
            need(bool(choices));v=choices[0];ed=(current,v);left.remove(ed)
            need(ed in es and ed not in used and v not in path);used.add(ed);path.append(v);current=v
        need(sum(e in cut for e in zip(path,path[1:]))==1)
        paths.append([node(v) for v in path])
    need(not left and used==flow)
    return dict(status=status,all_path_count=str(total),edge_disjoint_path_count=str(k),certificate=dict(edge_disjoint_paths=paths,source_side_nodes=[node(u) for u in sorted(S)],target_side_nodes=[node(u) for u in sorted(T)],crossing_edges=[edge(u,v) for u,v in sorted(cut)],cardinality=str(k),residual_reverse_steps=reversals))
def audit(req):
    if type(req) is not dict or set(req)!={"all_path_request","all_path_sha256"} or len(canon(req).encode("ascii"))>524288:bad()
    r=req["all_path_request"];actual=D.audit(r)
    if digest(actual)!=req["all_path_sha256"]:bad("RECEIPT_BINDING")
    q=r["shortest"];graphs={side:graph(q[side]) for side in ("before","after")}
    pairs=[]
    for p in actual["pairs"]:
        s=("step",p["producer_id"]);t=key(p["target"])
        b,a=(certificate(*graphs[side],s,t,p[side]) for side in ("before","after"))
        pairs.append(dict(producer_id=p["producer_id"],target=p["target"],before=b,after=a,edge_disjoint_count_delta=str(int(a["edge_disjoint_path_count"])-int(b["edge_disjoint_path_count"])),certificate_unchanged=b["certificate"]==a["certificate"]))
    out=dict(schema="pocket.lattice.l17.edge_disjoint_path_certificates.v1",scope="Mathematical unit-capacity path family and partition certificate for supplied declared typed DAG only; no graph modification, deletion, ranking, operational resilience, execution, causality or truth claim.",all_path_sha256=digest(actual),request_sha256=digest(req),before_claims_sha256=actual["before_claims_sha256"],after_claims_sha256=actual["after_claims_sha256"],pair_count=len(pairs),pairs=pairs,dependency_pins=PINS)
    if len(canon(out).encode("ascii"))+1>1048576:bad("OUTPUT_CAP")
    return out
def main():
    try:
        raw=sys.stdin.buffer.read(524289)
        if len(raw)>524288:bad()
        a=D.C.A.old
        req=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=a._object,parse_int=a._number,parse_float=a._number,parse_constant=a._number)
        out=audit(req)
    except Refused as x:
        print(canon({"error":str(x)}),file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,RuntimeError,UnicodeError,RecursionError,OverflowError,OSError):
        print('{"error":"INVALID_INPUT"}',file=sys.stderr);return 2
    print(canon(out));return 0
if __name__=="__main__":raise SystemExit(main())
