"""Declared directed shortest path multiplicity and mandatory witness membership."""
import collections
import hashlib
import json
from pathlib import Path
import re
import sys
import types
ROOT=Path(__file__).resolve().parents[3]
PINS=(
('portable_lattice/l17/descendant-delta/descendant_delta.py',5898,'ccd8f01c8a700d0f36b790b14d28c24dc2f2ac97b997d02c656d7a38da7a5008'),
('portable_lattice/l17/graph-delta/graph_delta.py',7046,'37f20be9220487cfa24211cffe968e4cd05a82abd2b0cee66cb93e190fcd0d3d'),
('portable_lattice/l17/provenance_dag.py',8332,'ae966054e98e7fceaee2b89630af0ea2c84164eec0397fdefc7c7ad7778289a6'))
MAX_WIRE=524288
MAX_OUTPUT=1048576
MAX_NODES=64
MAX_EDGES=128
MAX_PAIRS=8
SIDES=('before','after')
ERROR=b'{"error":"INVALID_INPUT"}\n'
def check(v):
    if not v:raise ValueError('invalid shortest path request')
def exact(v,ks):check(type(v) is dict and set(v)==set(ks))
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def digest(v):return hashlib.sha256(canon(v)).hexdigest()
def is_digest(v):return type(v) is str and re.fullmatch('[0-9a-f]{64}',v) is not None
def node(k):return dict(type=k[0],id=k[1])
def edge(a,b):return {'from':node(a),'to':node(b),'role':'input' if a[0]=='dataset' else 'output'}
def key(v):return v['type'],v['id']
def _load():
    # Exact three literal source bytes are preflighted before B activation.
    # B and A independently repeat their own fixed source gates.
    saved=[]
    for rel,size,pin in PINS:
        p=ROOT/rel
        with p.open('rb') as f:raw=f.read(size+1)
        check(len(raw)==size and hashlib.sha256(raw).hexdigest()==pin);saved.append((p,raw))
    p,raw=saved[0];m=types.ModuleType('_lattice_l17_shortest_reviewed_descendants');m.__file__=str(p)
    exec(compile(raw,str(p),'exec',dont_inherit=True),m.__dict__);return m
try:B=_load()
except (ValueError,OSError,ImportError,SyntaxError):sys.stderr.buffer.write(ERROR);raise SystemExit(2)
A=B.a
def capped(g):
    exact(g,('datasets','steps'));check(type(g['datasets']) is list and type(g['steps']) is list and len(g['datasets'])+len(g['steps'])<=MAX_NODES)
    edges=0
    for s in g['steps']:
        exact(s,('step_id','inputs','outputs'));check(type(s['inputs']) is list and type(s['outputs']) is list)
        edges+=len(s['inputs'])+len(s['outputs']);check(edges<=MAX_EDGES)
def graph(g):
    # Actual A already validated all declarations. Independently rebuild
    # directed typed adjacency and reverse adjacency from supplied records.
    adj={('dataset',x['dataset_id']):set() for x in g['datasets']}
    adj.update({('step',s['step_id']):set() for s in g['steps']})
    rev={k:set() for k in adj}
    for s in g['steps']:
        n=('step',s['step_id'])
        for i in s['inputs']:u=('dataset',i);adj[u].add(n);rev[n].add(u)
        for j in s['outputs']:v=('dataset',j);adj[n].add(v);rev[v].add(n)
    return adj,rev
def distances(start,adj):
    d={start:0};queue=collections.deque([start])
    while queue:
        u=queue.popleft()
        for v in adj[u]:
            if v not in d:d[v]=d[u]+1;queue.append(v)
    return d
def counts(start,adj,d):
    c=collections.defaultdict(int);c[start]=1
    for u in sorted(d,key=lambda v:(d[v],v)):
        for v in adj[u]:
            if d.get(v)==d[u]+1:c[v]+=c[u]
    check(set(c)==set(d) and all(x>0 for x in c.values()))
    return c
def valid_witness(w,s,t,d,adj):
    check(w is not None and w['distance_edges']==d)
    path=[key(v) for v in w['path']];check(len(path)==d+1 and path[0]==s and path[-1]==t and len(set(path))==len(path))
    check(all(v in adj[u] for u,v in zip(path,path[1:])))
    check(w['edge_roles']==['input' if u[0]=='dataset' else 'output' for u in path[:-1]])
    return digest(dict(path=w['path'],distance_edges=w['distance_edges'],edge_roles=w['edge_roles']))
def analyze(s,t,adj,rev,brow,arow,side):
    fw={key(x['node']):x[side] for x in brow['descendants']}.get(t)
    # A reverse receipt names this specific ancestor in target's side.
    rr=arow[side];rw={key(x['ancestor']):x for x in rr['ancestors']}.get(s)
    present_s=s in adj;present_t=t in adj
    check(brow[side+'_status']==('present' if present_s else 'absent'))
    check(rr['status']==('present' if present_t else 'absent'))
    out=dict(status='unreachable',distance_edges=None,shortest_path_count='0',forward_witness_sha256=None,reverse_witness_sha256=None,nodes=[],edges=[])
    if not (present_s and present_t):
        check(fw is None and rw is None)
        out['status']='both_absent' if not present_s and not present_t else 'producer_absent' if not present_s else 'target_absent'
        return out
    d=distances(s,adj)
    if t not in d:
        check(fw is None and rw is None);return out
    back=distances(t,rev);length=d[t]
    check(length>0 and back[s]==length)
    fcount=counts(s,adj,d);bcount=counts(t,rev,back);total=fcount[t]
    check(total==bcount[s] and total>0)
    out.update(status='reachable',distance_edges=length,shortest_path_count=str(total),
               forward_witness_sha256=valid_witness(fw,s,t,length,adj),reverse_witness_sha256=valid_witness(rw,s,t,length,adj))
    ns={u:fcount[u]*bcount[u] for u in d if u in back and d[u]+back[u]==length}
    es={(u,v):fcount[u]*bcount[v] for u in ns for v in adj[u] if v in ns and d[u]+1==d[v]}
    check(ns[s]==ns[t]==total)
    incoming=collections.Counter();outgoing=collections.Counter();layers=collections.Counter();edge_layers=collections.Counter()
    for (u,v),n in es.items():
        check(0<n<=total);outgoing[u]+=n;incoming[v]+=n;edge_layers[d[u]]+=n
    for u,n in ns.items():
        check(0<n<=total);check(incoming[u]==(0 if u==s else n) and outgoing[u]==(0 if u==t else n));layers[d[u]]+=n
    check(set(layers)==set(range(length+1)) and all(n==total for n in layers.values()))
    check(set(edge_layers)==set(range(length)) and all(n==total for n in edge_layers.values()))
    out['nodes']=[dict(node=node(u),path_count=str(n),mandatory=n==total) for u,n in sorted(ns.items())]
    out['edges']=[dict(edge(u,v),path_count=str(n),mandatory=n==total) for (u,v),n in sorted(es.items())]
    return out
def mandatory_nodes(r):return {key(x['node']) for x in r['nodes'] if x['mandatory']}
def mandatory_edges(r):return {(key(x['from']),key(x['to'])) for x in r['edges'] if x['mandatory']}
def audit(q):
    exact(q,('before','after','pairs','descendant_receipt_sha256','ancestry_receipt_sha256'))
    check(is_digest(q['descendant_receipt_sha256']) and is_digest(q['ancestry_receipt_sha256']))
    for side in SIDES:capped(q[side])
    raw=q['pairs'];check(type(raw) is list and 1<=len(raw)<=MAX_PAIRS);pairs=set()
    for x in raw:
        exact(x,('producer_id','target'));p=A.old._id(x['producer_id']);t=x['target'];exact(t,('type','id'));check(t['type'] in ('step','dataset'))
        dest=(t['type'],A.old._id(t['id']));check(dest!=('step',p) and (p,dest) not in pairs);pairs.add((p,dest))
    sources=sorted({p for p,_ in pairs});targets=[node(t) for t in sorted({t for _,t in pairs})]
    b_req=dict(before=q['before'],after=q['after'],changed_producer_ids=sources)
    a_req=dict(before=q['before'],after=q['after'],targets=targets)
    # Recompute complete actual B forward and actual A reverse receipts.
    b=B.audit(b_req);a=A.audit(a_req)
    check(digest(b)==q['descendant_receipt_sha256'] and digest(a)==q['ancestry_receipt_sha256'])
    gs={side:graph(q[side]) for side in SIDES}
    for side,(adj,_) in gs.items():
        check(b[side+'_claims_sha256']==a[side+'_claims_sha256'])
        check(len(adj)==a['nodes'][side+'_count']==b['graph_delta_nodes'][side+'_count'])
        check(sum(map(len,adj.values()))==a['edges'][side+'_count']==b['graph_delta_edges'][side+'_count'])
    b_rows={x['producer_id']:x for x in b['producers']};a_rows={key(x['target']):x for x in a['targets']}
    out=[]
    for p,t in sorted(pairs):
        s=('step',p);before,after=(analyze(s,t,*gs[side],b_rows[p],a_rows[t],side) for side in SIDES)
        common=before['status']==after['status']=='reachable'
        bn,an=mandatory_nodes(before),mandatory_nodes(after);be,ae=mandatory_edges(before),mandatory_edges(after)
        out.append(dict(producer_id=p,target=node(t),before=before,after=after,
                        shortest_path_count_delta=str(int(after['shortest_path_count'])-int(before['shortest_path_count'])),
                        distance_delta_edges=after['distance_edges']-before['distance_edges'] if common else None,
                        forward_witness_unchanged=before['forward_witness_sha256']==after['forward_witness_sha256'] if common else None,
                        reverse_witness_unchanged=before['reverse_witness_sha256']==after['reverse_witness_sha256'] if common else None,
                        mandatory_nodes_added=[node(x) for x in sorted(an-bn)],mandatory_nodes_removed=[node(x) for x in sorted(bn-an)],
                        mandatory_edges_added=[edge(*x) for x in sorted(ae-be)],mandatory_edges_removed=[edge(*x) for x in sorted(be-ae)]))
    result=dict(schema='pocket.lattice.l17.shortest_redundancy.v1',
        scope='Supplied valid declared typed DAG shortest paths only. Mandatory means every shortest directed path for this pair, not every possible path or causal necessity. No ranking, changes, invalidation, source truth or execution.',
        input_sha256=digest(q),descendant_receipt_sha256=digest(b),ancestry_receipt_sha256=digest(a),before_claims_sha256=a['before_claims_sha256'],after_claims_sha256=a['after_claims_sha256'],
        pair_count=len(out),pairs=out,source_truth_verified=False,graph_modified=False)
    check(len(canon(result))+1<=MAX_OUTPUT);return result
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_WIRE+1);check(len(raw)<=MAX_WIRE)
        q=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=A.old._object,parse_int=A.old._number,parse_float=A.old._number,parse_constant=A.old._number)
        result=audit(q)
    except A.InvalidGraph:sys.stderr.write('{"error":"INVALID_GRAPH"}\n');return 2
    except (ValueError,TypeError,KeyError,UnicodeError,RecursionError,OverflowError):sys.stderr.buffer.write(ERROR);return 2
    sys.stdout.buffer.write(canon(result)+b'\n');return 0
if __name__=='__main__':raise SystemExit(main())
