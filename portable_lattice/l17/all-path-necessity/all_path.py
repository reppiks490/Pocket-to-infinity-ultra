"""All directed paths in exact validated supplied typed DAGs, never execution."""
from collections import Counter,deque
import hashlib,json,sys
from pathlib import Path
from types import ModuleType
ROOT=Path(__file__).resolve().parents[3]
PINS=(
 ("portable_lattice/l17/shortest-redundancy/shortest_redundancy.py",10280,"86fb0c1cf9643165d63ea02edce74038236a16655911d0d536db5ea74037ec74"),
 ("portable_lattice/l17/descendant-delta/descendant_delta.py",5898,"ccd8f01c8a700d0f36b790b14d28c24dc2f2ac97b997d02c656d7a38da7a5008"),
 ("portable_lattice/l17/graph-delta/graph_delta.py",7046,"37f20be9220487cfa24211cffe968e4cd05a82abd2b0cee66cb93e190fcd0d3d"),
 ("portable_lattice/l17/provenance_dag.py",8332,"ae966054e98e7fceaee2b89630af0ea2c84164eec0397fdefc7c7ad7778289a6"),
)
MAX_WIRE=524288
MAX_OUTPUT=1048576
SIDES=("before","after")
def require(ok):
 if not ok:raise ValueError("invalid_all_path")
def _pins():
 checked=[]
 for rel,n,h in PINS:
  p=ROOT/rel;require(not p.is_symlink())
  with p.open("rb") as f:b=f.read(n+1)
  require(len(b)==n and hashlib.sha256(b).hexdigest()==h);checked.append((p,b))
 return checked
def _load():
 p,b=_pins()[0];m=ModuleType("_lattice_l17_v3_d_reviewed_C");m.__file__=str(p)
 exec(compile(b,str(p),"exec",dont_inherit=True),m.__dict__);return m
try:C=_load()
except (ValueError,OSError,ImportError,SyntaxError):
 if __name__=="__main__":print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);raise SystemExit(2)
 raise
def node(n):return dict(type=n[0],id=n[1])
def key(v):return v["type"],v["id"]
def edge(a,b):return {"from":node(a),"to":node(b),"role":"input" if a[0]=="dataset" else "output"}
def _graph(g):
 # Actual C/B/A already validate graph shape/caps, references and DAG.
 # Independently build explicit typed edges and Kahn topological order.
 ns={("dataset",d["dataset_id"]) for d in g["datasets"]}|{("step",s["step_id"]) for s in g["steps"]}
 es=[]
 for s in g["steps"]:
  v=("step",s["step_id"])
  es.extend((("dataset",x),v) for x in s["inputs"]);es.extend((v,("dataset",x)) for x in s["outputs"])
 require(len(es)==len(set(es)) and all(a in ns and b in ns for a,b in es))
 adj={n:[] for n in ns};incoming=Counter({n:0 for n in ns})
 for u,v in es:adj[u].append(v);incoming[v]+=1
 q=deque(sorted(n for n in ns if incoming[n]==0));order=[]
 while q:
  u=q.popleft();order.append(u)
  for v in sorted(adj[u]):
   incoming[v]-=1
   if incoming[v]==0:q.append(v)
 require(len(order)==len(ns) and len(set(order))==len(ns))
 index={n:i for i,n in enumerate(order)}
 require(all(index[u]<index[v] for u,v in es))
 return adj,order,es
def _all(source,target,g,c):
 adj,order,es=g
 present_s=source in adj;present_t=target in adj
 if not(present_s and present_t):status="both_absent" if not present_s and not present_t else "producer_absent" if not present_s else "target_absent"
 else:status="unreachable"
 prefix=Counter({source:1}) if present_s else Counter()
 for u in order:
  for v in adj[u]:prefix[v]+=prefix[u]
 total=prefix[target] if present_s and present_t else 0
 if total:status="reachable"
 require(status==c["status"])
 out=dict(status=status,all_path_count=str(total),shortest_path_count=c["shortest_path_count"],shortest_distance_edges=c["distance_edges"],
          forward_witness_sha256=c["forward_witness_sha256"],reverse_witness_sha256=c["reverse_witness_sha256"],
          nodes=[],edges=[],shortest_only_mandatory_nodes=[],shortest_only_mandatory_edges=[])
 sc=int(c["shortest_path_count"])
 if not total:
  require(sc==0 and c["nodes"]==[] and c["edges"]==[] and c["distance_edges"] is None);return out
 require(0<sc<=total and c["distance_edges"] is not None)
 suffix=Counter({target:1})
 for u in reversed(order):
  for v in adj[u]:suffix[u]+=suffix[v]
 require(suffix[source]==total)
 ns={u:prefix[u]*suffix[u] for u in order if prefix[u] and suffix[u]}
 edges={(u,v):prefix[u]*suffix[v] for u,v in es if prefix[u] and suffix[v]}
 require(ns[source]==ns[target]==total)
 incoming=Counter();outgoing=Counter()
 for (u,v),count in edges.items():
  require(0<count<=total and u in ns and v in ns)
  outgoing[u]+=count;incoming[v]+=count
 for u,count in ns.items():
  require(0<count<=total and incoming[u]==(0 if u==source else count) and outgoing[u]==(0 if u==target else count))
 cns={key(n["node"]):n for n in c["nodes"]};ces={(key(e["from"]),key(e["to"])):e for e in c["edges"]}
 require(set(cns)<=set(ns) and set(ces)<=set(edges))
 for u,v in cns.items():require(0<int(v["path_count"])<=ns[u] and v["mandatory"]==(int(v["path_count"])==sc))
 for (u,v),e in ces.items():require(e["role"]==edge(u,v)["role"] and 0<int(e["path_count"])<=edges[u,v] and e["mandatory"]==(int(e["path_count"])==sc))
 mn={u for u,k in ns.items() if k==total};me={e for e,k in edges.items() if k==total}
 cmn={u for u,n in cns.items() if n["mandatory"]};cme={e for e,v in ces.items() if v["mandatory"]}
 require(mn<=cmn and me<=cme)
 out["nodes"]=[dict(node=node(u),path_count=str(n),mandatory=n==total,on_shortest=u in cns,shortest_mandatory=u in cmn) for u,n in sorted(ns.items())]
 out["edges"]=[dict(edge(u,v),path_count=str(n),mandatory=n==total,on_shortest=(u,v) in ces,shortest_mandatory=(u,v) in cme) for (u,v),n in sorted(edges.items())]
 out["shortest_only_mandatory_nodes"]=[node(u) for u in sorted(cmn-mn)]
 out["shortest_only_mandatory_edges"]=[edge(u,v) for u,v in sorted(cme-me)]
 return out
def _m(r):
 return {key(x["node"]) for x in r["nodes"] if x["mandatory"]},{(key(x["from"]),key(x["to"])) for x in r["edges"] if x["mandatory"]}
def audit(req):
 _pins();require(type(req) is dict and set(req)=={"shortest","shortest_sha256"})
 require(len(C.canon(req))<=MAX_WIRE and C.is_digest(req["shortest_sha256"]))
 q=req["shortest"];cr=C.audit(q);require(C.digest(cr)==req["shortest_sha256"])
 graphs={side:_graph(q[side]) for side in SIDES};pairs=[]
 for p in cr["pairs"]:
  s=("step",p["producer_id"]);t=key(p["target"])
  before,after=(_all(s,t,graphs[side],p[side]) for side in SIDES)
  bn,be=_m(before);an,ae=_m(after)
  pairs.append(dict(producer_id=p["producer_id"],target=p["target"],before=before,after=after,
    all_path_count_delta=str(int(after["all_path_count"])-int(before["all_path_count"])),
    shortest_path_count_delta=p["shortest_path_count_delta"],distance_delta_edges=p["distance_delta_edges"],
    forward_witness_unchanged=p["forward_witness_unchanged"],reverse_witness_unchanged=p["reverse_witness_unchanged"],
    mandatory_nodes_added=[node(u) for u in sorted(an-bn)],mandatory_nodes_removed=[node(u) for u in sorted(bn-an)],
    mandatory_edges_added=[edge(u,v) for u,v in sorted(ae-be)],mandatory_edges_removed=[edge(u,v) for u,v in sorted(be-ae)]))
 result=dict(schema="pocket.lattice.l17.all_path_necessity.v1",
 scope="All directed paths in supplied valid declared typed DAG only; no causality, real execution, invalidation or source truth.",
 input_sha256=C.digest(req),shortest_sha256=req["shortest_sha256"],descendant_receipt_sha256=cr["descendant_receipt_sha256"],ancestry_receipt_sha256=cr["ancestry_receipt_sha256"],
 before_claims_sha256=cr["before_claims_sha256"],after_claims_sha256=cr["after_claims_sha256"],pair_count=len(pairs),pairs=pairs,graph_modified=False,source_truth_verified=False)
 require(len(C.canon(result))+1<=MAX_OUTPUT);return result
def main():
 try:
  require(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_WIRE+1);require(len(raw)<=MAX_WIRE)
  a=C.A.old;req=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=a._object,parse_int=a._number,parse_float=a._number,parse_constant=a._number)
  sys.stdout.buffer.write(C.canon(audit(req))+b"\n");return 0
 except C.A.InvalidGraph:print('{"error":"INVALID_GRAPH"}',file=sys.stderr);return 2
 except (ValueError,TypeError,KeyError,UnicodeError,RecursionError,OverflowError,OSError):
  print('{"error":"INVALID_INPUT"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
