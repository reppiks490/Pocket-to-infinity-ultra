"""Exact ordered waypoint sequence support in declared typed DAGs."""
import collections
import hashlib
import heapq
import json
from pathlib import Path
import re
import sys
import types

ROOT=Path(__file__).resolve().parents[3]
PINS=(
('portable_lattice/l17/all-path-necessity/all_path.py', 7869, '3e3048665813ff63106f2968d59382972d0392d509e6f62cd595a3ee6bdd0f04'),
('portable_lattice/l17/shortest-redundancy/shortest_redundancy.py', 10280, '86fb0c1cf9643165d63ea02edce74038236a16655911d0d536db5ea74037ec74'),
('portable_lattice/l17/descendant-delta/descendant_delta.py', 5898, 'ccd8f01c8a700d0f36b790b14d28c24dc2f2ac97b997d02c656d7a38da7a5008'),
('portable_lattice/l17/graph-delta/graph_delta.py', 7046, '37f20be9220487cfa24211cffe968e4cd05a82abd2b0cee66cb93e190fcd0d3d'),
('portable_lattice/l17/provenance_dag.py', 8332, 'ae966054e98e7fceaee2b89630af0ea2c84164eec0397fdefc7c7ad7778289a6'),
)
MAX_WIRE=524288
MAX_OUTPUT=1048576
MAX_STATES=65
SIDES=('before','after')
def check(v):
    if not v:raise ValueError('invalid waypoint support')
def exact(v,ks):check(type(v) is dict and set(v)==set(ks))
def canon(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(',',':')).encode('ascii')
def digest(v):return hashlib.sha256(canon(v)).hexdigest()
def load():
    held=[]
    for rel,size,pin in PINS:
        p=ROOT/rel;check(not p.is_symlink())
        with p.open('rb') as f:b=f.read(size+1)
        check(len(b)==size and hashlib.sha256(b).hexdigest()==pin);held.append((p,b))
    # Entire fixed literal source closure preflighted before same checked
    # bytes of actual D activate; D/C/B/A nested guards independently recheck.
    p,b=held[0];m=types.ModuleType('_lattice_l17_f_reviewed_all_path');m.__file__=str(p)
    exec(compile(b,str(p),'exec',dont_inherit=True),m.__dict__);return m
try:D=load()
except (ValueError,OSError,ImportError,SyntaxError):
    if __name__=='__main__':print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);raise SystemExit(2)
    raise
def key(n):
    exact(n,('type','id'));check(type(n['type']) is str and n['type'] in ('step','dataset') and type(n['id']) is str)
    return n['type'],n['id']
def graph(g):
    # Actual D has already qualified graph declarations, independently
    # reconstruct adjacency and heap-based topological order.
    ns={('dataset',d['dataset_id']) for d in g['datasets']}|{('step',s['step_id']) for s in g['steps']}
    check(len(ns)==len(g['datasets'])+len(g['steps'])<=64)
    edges=[]
    for s in g['steps']:
        u=('step',s['step_id'])
        edges.extend((('dataset',x),u) for x in s['inputs'])
        edges.extend((u,('dataset',x)) for x in s['outputs'])
    check(len(edges)==len(set(edges))<=128 and all(u in ns and v in ns for u,v in edges))
    adj={n:[] for n in ns};indeg=collections.Counter({n:0 for n in ns})
    for u,v in edges:adj[u].append(v);indeg[v]+=1
    heap=[n for n in ns if not indeg[n]];heapq.heapify(heap);order=[]
    while heap:
        u=heapq.heappop(heap);order.append(u)
        for v in adj[u]:
            indeg[v]-=1
            if not indeg[v]:heapq.heappush(heap,v)
    check(len(order)==len(ns));pos={n:i for i,n in enumerate(order)}
    check(all(pos[u]<pos[v] for u,v in edges));return adj,order
def profile(s,t,way,g,d):
    adj,order=g;n=len(way)
    present=[x in adj for x in way]
    if s not in adj or t not in adj:
        status='both_absent' if s not in adj and t not in adj else 'producer_absent' if s not in adj else 'target_absent'
        found=collections.Counter()
    else:
        lookup={u:i for i,u in enumerate(way)}
        # No full path expansion: each state at a node stores only a finite
        # sequence of distinct caller waypoint ordinals and exact prefix count.
        state={u:collections.Counter() for u in adj};state[s][()]=1
        for u in order:
            if u==t:continue
            for v in adj[u]:
                for seq,k in state[u].items():
                    if v in lookup:
                        j=lookup[v];check(j not in seq);new=seq+(j,)
                    else:new=seq
                    state[v][new]+=k
                check(len(state[v])<=MAX_STATES)
        found=state[t];status='reachable' if found else 'unreachable'
    total=sum(found.values());check(status==d['status'] and total==int(d['all_path_count']))
    per=[sum(k for seq,k in found.items() if i in seq) for i in range(n)]
    actual={key(x['node']):int(x['path_count']) for x in d['nodes']}
    check(per==[actual.get(u,0) for u in way] and all(v==0 or present[i] for i,v in enumerate(per)))
    check(len(found)<=MAX_STATES and all(k>0 and len(seq)==len(set(seq)) and all(0<=i<n for i in seq) for seq,k in found.items()))
    any_order=sum(k for seq,k in found.items() if len(seq)==n);ordered=found[tuple(range(n))]
    check(0<=ordered<=any_order<=total)
    return dict(status=status,all_path_count=str(total),waypoint_present=present,waypoint_path_counts=[str(x) for x in per],
        visitation_sequences=[dict(waypoint_ordinals=list(seq),path_count=str(k)) for seq,k in sorted(found.items()) if k],
        all_waypoints_any_order_count=str(any_order),all_waypoints_caller_order_count=str(ordered))
def audit(q):
    exact(q,('all_path_request','all_path_sha256','waypoints'))
    check(type(q['all_path_sha256']) is str and re.fullmatch('[0-9a-f]{64}',q['all_path_sha256']) is not None)
    d=D.audit(q['all_path_request']);check(digest(d)==q['all_path_sha256'])
    raw=q['all_path_request']['shortest'];graphs={s:graph(raw[s]) for s in SIDES}
    pairs={(p['producer_id'],key(p['target'])) for p in d['pairs']}
    check(len(pairs)==d['pair_count']<=8)
    waypoints=q['waypoints'];check(type(waypoints) is list and len(waypoints)==len(pairs))
    declared={};known=set(graphs['before'][0])|set(graphs['after'][0])
    for w in waypoints:
        exact(w,('producer_id','target','nodes'));check(type(w['producer_id']) is str)
        p=(w['producer_id'],key(w['target']));check(p in pairs and p not in declared)
        ns=w['nodes'];check(type(ns) is list and 1<=len(ns)<=4)
        keys=[key(x) for x in ns];check(len(set(keys))==len(keys) and all(x in known and x not in (('step',p[0]),p[1]) for x in keys))
        declared[p]=(ns,keys)
    check(set(declared)==pairs)
    out=[]
    for p in d['pairs']:
        s=('step',p['producer_id']);t=key(p['target']);ns,way=declared[p['producer_id'],t]
        z={side:profile(s,t,way,graphs[side],p[side]) for side in SIDES}
        out.append(dict(producer_id=p['producer_id'],target=p['target'],waypoints_sha256=digest(ns),waypoint_count=len(way),**z,
            any_order_path_count_delta=str(int(z['after']['all_waypoints_any_order_count'])-int(z['before']['all_waypoints_any_order_count'])),
            caller_order_path_count_delta=str(int(z['after']['all_waypoints_caller_order_count'])-int(z['before']['all_waypoints_caller_order_count']))))
    result=dict(schema='pocket.lattice.l17.waypoint_support.v1',
        scope='Exact ordered visitation sequences of explicit caller waypoint ordinals in declared DAG paths only. No actual execution, inferred identity/causality, ranking or graph change.',
        input_sha256=digest(q),all_path_sha256=digest(d),before_claims_sha256=d['before_claims_sha256'],after_claims_sha256=d['after_claims_sha256'],
        waypoints_sha256=digest(waypoints),pair_count=len(out),pairs=out,graph_modified=False,source_truth_verified=False)
    check(len(canon(result))+1<=MAX_OUTPUT);return result
def main():
    try:
        check(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_WIRE+1);check(len(raw)<=MAX_WIRE)
        a=D.C.A.old;q=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=a._object,parse_int=a._number,parse_float=a._number,parse_constant=a._number)
        sys.stdout.buffer.write(canon(audit(q))+b'\n');return 0
    except D.C.A.InvalidGraph:print('{"error":"INVALID_GRAPH"}',file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,UnicodeError,RecursionError,OverflowError,OSError):print('{"error":"INVALID_INPUT"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
