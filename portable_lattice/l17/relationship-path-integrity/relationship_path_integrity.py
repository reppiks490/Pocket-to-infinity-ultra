"""Exact declared dataset-path support of explicit content-bound FK checks."""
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
('portable_lattice/l17/provenance_dag.py', 8332, 'ae966054e98e7fceaee2b89630af0ea2c84164eec0397fdefc7c7ad7778289a6'),
('portable_lattice/l07/foreign_key_audit.py', 5004, '38e610a730148306577e502015fc400eda5f2a4f2f3d9e866e4a22c81e3fbc17'),
)
ERROR=b'{"error":{"code":"INVALID_INPUT","message":"Expected bounded exact declared relationship path audit."}}\n'
MAX_WIRE=524288
MAX_OUTPUT=262144
MASKS=('all_checked_pass','failure_only','unreviewed_only','failure_and_unreviewed')
DOMAIN='utf8_sorted_json_rows_v1'
def check(v):
    if not v:raise ValueError('invalid declared relationship path integrity')
def exact(v,ks):check(type(v) is dict and set(v)==set(ks))
def canon(v,ascii=True):return json.dumps(v,sort_keys=True,ensure_ascii=ascii,separators=(',',':'),allow_nan=False).encode('ascii' if ascii else 'utf-8','strict')
def digest(v,ascii=True):return hashlib.sha256(canon(v,ascii)).hexdigest()
def is_digest(v):return type(v) is str and re.fullmatch('[0-9a-f]{64}',v) is not None
def load():
    held=[]
    for rel,size,pin in PINS:
        p=ROOT/rel;check(not p.is_symlink())
        with p.open('rb') as f:b=f.read(size+1)
        check(len(b)==size and hashlib.sha256(b).hexdigest()==pin);held.append((p,b))
    # Both exact literal runtime source buffers verified before either
    # activates. No caller paths, module lookup or cached bytecode.
    out=[]
    for (p,b),name in zip(held,('_l17g_reviewed_dag','_l17g_reviewed_fk')):
        m=types.ModuleType(name);m.__file__=str(p)
        exec(compile(b,str(p),'exec',dont_inherit=True),m.__dict__);out.append(m)
    return out
try:G,FK=load()
except (ValueError,OSError,ImportError,SyntaxError):sys.stderr.buffer.write(ERROR);raise SystemExit(2)
def build_graph(q,actual):
    # Independently reconstruct typed adjacency, Kahn order, exact edge
    # cardinalities and syntactic dataset->step->dataset transition triples.
    ds={d['dataset_id']:d for d in q['datasets']};ss={s['step_id']:s for s in q['steps']}
    check(len(ds)==len(q['datasets'])<=32 and len(ss)==len(q['steps'])<=32)
    nodes={('dataset',k) for k in ds}|{('step',k) for k in ss}
    adj={n:[] for n in nodes};incoming=collections.Counter({n:0 for n in nodes});edges=set();triples=set()
    def edge(a,b):
        check(a in nodes and b in nodes and (a,b) not in edges)
        edges.add((a,b));adj[a].append(b);incoming[b]+=1
    for sid,z in ss.items():
        for p in z['inputs']:edge(('dataset',p),('step',sid))
        for c in z['outputs']:edge(('step',sid),('dataset',c))
        for p in z['inputs']:
            for c in z['outputs']:
                triples.add((p,sid,c));check(len(triples)<=128)
        check(len(edges)<=128)
    check(len(edges)==actual['counts']['known_edges']==actual['counts']['declared_edges'])
    heap=[n for n in nodes if not incoming[n]];heapq.heapify(heap);order=[]
    while heap:
        u=heapq.heappop(heap);order.append(u)
        for v in adj[u]:
            incoming[v]-=1
            if not incoming[v]:heapq.heappush(heap,v)
    check(len(order)==len(nodes))
    reported=[(n['type'],n['id']) for n in actual['topological_order']]
    check(len(reported)==len(nodes) and set(reported)==nodes)
    pos={n:i for i,n in enumerate(reported)}
    check(all(pos[a]<pos[b] for a,b in edges))
    return ds,adj,order,triples
def fk_counts(parents,children,pk,ck):
    # Independent canonical JSON typed-key tuple equality; unlike source
    # L07's float.hex tuple representation, canonical finite JSON
    # distinguishes bool/int/real/text and signed real zero.
    def classify(r,keys):
        if any(k not in r for k in keys):return None,'absent'
        if any(r[k] is None for k in keys):return None,'null'
        return tuple(canon(r[k]) for k in keys),None
    p=[classify(r,pk) for r in parents];by=collections.Counter(k for k,s in p if s is None)
    pc=collections.Counter(s or ('unique' if by[k]==1 else 'duplicate') for k,s in p)
    cc=collections.Counter()
    for row in children:
        k,s=classify(row,ck);cc[s or ('orphan' if not by[k] else 'valid' if by[k]==1 else 'ambiguous')]+=1
    check(sum(pc.values())==len(parents) and sum(cc.values())==len(children))
    return dict(parents=dict(input=len(parents),**{s:pc[s] for s in ('unique','duplicate','absent','null')}),children=dict(input=len(children),**{s:cc[s] for s in ('valid','ambiguous','orphan','absent','null')}))
def audit(q):
    exact(q,('graph','graph_receipt_sha256','row_digest_domain','dataset_rows','relationships','source_dataset_id','target_dataset_id'))
    check(q['row_digest_domain']==DOMAIN and is_digest(q['graph_receipt_sha256']))
    graph=q['graph'];exact(graph,('datasets','steps'))
    check(type(graph['datasets']) is list and len(graph['datasets'])<=32 and type(graph['steps']) is list and len(graph['steps'])<=32)
    actual=G.audit(**graph);check(actual['valid'] is True and digest(actual)==q['graph_receipt_sha256'])
    ds,adj,order,triples=build_graph(graph,actual)
    s,t=q['source_dataset_id'],q['target_dataset_id']
    check(type(s) is str and type(t) is str and s!=t and s in ds and t in ds)
    raw=q['dataset_rows'];check(type(raw) is list and len(raw)<=16)
    rows={};row_count=0
    for z in raw:
        exact(z,('dataset_id','rows'));i=z['dataset_id'];rs=z['rows']
        check(type(i) is str and i in ds and i not in rows and type(rs) is list)
        row_count+=len(rs);check(row_count<=128)
        # Caller explicitly names the row-array digest domain. Do not
        # reinterpret unknown/unbound dataset claims or infer actual truth.
        check(digest(rs,False)==ds[i]['sha256']);rows[i]=rs
    links=q['relationships'];check(type(links) is list and len(links)<=8)
    reviewed={};used=set()
    for z in links:
        exact(z,('parent_dataset_id','step_id','child_dataset_id','parent_keys','child_keys','receipt_sha256'))
        p,i,c=(z[k] for k in ('parent_dataset_id','step_id','child_dataset_id'))
        check(all(type(v) is str for v in (p,i,c)))
        key=p,i,c;check(key in triples and key not in reviewed and p in rows and c in rows and is_digest(z['receipt_sha256']))
        # Actual FK validates full flat scalar rows, ordered composite keys
        # and returns exact receipt; raw row witnesses never emitted here.
        fk=FK.audit(rows[p],rows[c],z['parent_keys'],z['child_keys'])
        check(digest(fk)==z['receipt_sha256'])
        counts=fk_counts(rows[p],rows[c],z['parent_keys'],z['child_keys']);check(counts==fk['counts'])
        pc=counts['parents'];cc=counts['children']
        if pc['unique']!=pc['input'] or cc['valid']!=cc['input']:mask=1;detail='checked_fk_failure'
        elif not cc['input']:mask=2;detail='empty_children_unqualified'
        else:mask=0;detail='checked_fk_pass'
        reviewed[key]=(mask,detail,counts,digest(fk));used.update((p,c))
    # Every supplied row array is necessary for an explicit validated link.
    check(used==set(rows))
    transitions=[];projected=collections.defaultdict(list)
    for p,i,c in sorted(triples):
        mask,detail,counts,receipt=reviewed.get((p,i,c),(2,'no_explicit_relationship_check',None,None))
        transitions.append(dict(parent_dataset_id=p,step_id=i,child_dataset_id=c,path_status=('checked_pass' if mask==0 else 'checked_fail' if mask==1 else 'unreviewed'),
            detail_status=detail,counts=counts,receipt_sha256=receipt))
        projected[p].append((c,mask))
    # Independent full bipartite path count (no link evidence applied).
    source=('dataset',s);target=('dataset',t);prefix=collections.Counter({source:1})
    for u in order:
        if u==target:continue
        for v in adj[u]:prefix[v]+=prefix[u]
    total=prefix[target]
    # Each compressed syntactic transition keeps its exact step identity,
    # even when distinct steps could otherwise have the same endpoints.
    # OR mask partitions paths into known-failure and unknown flags. No
    # graph altered, no path list or step execution.
    state={i:collections.Counter() for i in ds};state[s][0]=1
    for typ,u in order:
        if typ!='dataset' or u==t:continue
        for c,mask in projected[u]:
            for previous,n in state[u].items():state[c][previous|mask]+=n
    found=state[t];check(sum(found.values())==total)
    result=dict(schema='pocket.lattice.l17.relationship_path_integrity.v1',
        scope='Exact syntactic declared dataset-to-dataset paths with explicit content-bound FK check evidence only. No inferred relationship, actual lineage, source truth, scheduling or execution.',
        input_sha256=digest(q),graph_receipt_sha256=digest(actual),graph_claims_sha256=actual['claims_sha256'],row_digest_domain=DOMAIN,
        source_dataset_id=s,target_dataset_id=t,classification='reachable' if total else 'unreachable',all_declared_path_count=str(total),
        path_counts={k:str(found[i]) for i,k in enumerate(MASKS)},actual_fk_receipt_count=len(reviewed),content_bound_dataset_count=len(rows),
        content_bound_dataset_digests=[dict(dataset_id=i,sha256=ds[i]['sha256']) for i in sorted(rows)],
        transition_count=len(transitions),transition_statuses=transitions,
        graph_modified=False,source_truth_verified=False,actual_lineage_verified=False,raw_rows_disclosed=False,actual_execution_performed=False)
    check(len(canon(result))+1<=MAX_OUTPUT);return result
def main():
    try:
        check(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_WIRE+1);check(len(raw)<=MAX_WIRE)
        q=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=FK._object,parse_int=FK._int,parse_float=FK._float,parse_constant=FK._constant)
        v=audit(q)
    except (ValueError,TypeError,KeyError,UnicodeError,RecursionError,OverflowError,OSError):sys.stderr.buffer.write(ERROR);return 2
    sys.stdout.buffer.write(canon(v)+b'\n');return 0
if __name__=='__main__':raise SystemExit(main())
