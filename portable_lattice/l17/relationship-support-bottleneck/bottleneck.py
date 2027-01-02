"""Count evidence-masked mathematical dataset-disjoint paths, not real redundancy."""
import collections
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[3]
PINS=(
 ('portable_lattice/l17/provenance_dag.py',8332,'ae966054e98e7fceaee2b89630af0ea2c84164eec0397fdefc7c7ad7778289a6'),
 ('portable_lattice/l07/foreign_key_audit.py',5004,'38e610a730148306577e502015fc400eda5f2a4f2f3d9e866e4a22c81e3fbc17'),
 ('portable_lattice/l17/relationship-path-integrity/relationship_path_integrity.py',10073,'dc23247642c53e2cd1565cf4dd1751e11ddaa86c0f28acb4bda10b128a535721'),
)
MAX_WIRE=524288
ERROR=b'{"error":{"code":"INVALID_INPUT","message":"Expected bounded exact declared relationship bottleneck request."}}\n'
def check(x):
    if not x:raise ValueError('invalid bound or receipt')
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(x):return hashlib.sha256(x).hexdigest()
def obj(pairs):
    d={}
    for k,v in pairs:check(k not in d);d[k]=v
    return d
def integer(s):check(len(s)<=17);return int(s)
def real(s):
    v=float(s);check(math.isfinite(v));return v
def bad(_):raise ValueError('invalid numeric constant')
def decode(b):return json.loads(b.decode('utf-8','strict'),object_pairs_hook=obj,parse_int=integer,parse_float=real,parse_constant=bad)
def actual(req):
    buffers=[]
    for rel,size,digest in PINS:
        p=ROOT/rel;check(not p.is_symlink())
        with p.open('rb') as f:b=f.read(size+1)
        check(len(b)==size and sha(b)==digest);buffers.append((rel,b))
    # Stage only exact verified buffers at literal paths in a fresh private
    # tree, then run one fixed CLI; no caller path or generic dispatch.
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        for rel,b in buffers:
            p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
        raw=json.dumps(req,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode('utf-8')
        check(len(raw)<=MAX_WIRE)
        r=subprocess.run([sys.executable,'-I','-B',str(root/PINS[2][0])],input=raw,capture_output=True,timeout=30,cwd=td,env={'PATH':'/usr/bin:/bin','LC_ALL':'C','TZ':'UTC'})
        check(r.returncode==0 and not r.stderr and len(r.stdout)<=262144)
        out=decode(r.stdout);check(r.stdout==canon(out)+b'\n')
        return out

def max_disjoint(nodes,edges,s,t):
    # Each internal dataset is in/out split with unit capacity. Every
    # original transition has its own unit node, including direct s->t.
    # No shared original step capacity: G triples are syntactic relations.
    src=('out',s);dst=('in',t);capacity={};adj=collections.defaultdict(set)
    def add(a,b):
        check((a,b) not in capacity and (b,a) not in capacity)
        capacity[a,b]=1;adj[a].add(b);adj[b].add(a)
    for n in nodes-{s,t}:add(('in',n),('out',n))
    for e in sorted(edges):
        p,step,c=e
        if p==t or c==s:continue
        a=('out',p);v=('transition',p,step,c);b=('in',c)
        add(a,v);add(v,b)
    flow=collections.Counter();value=0
    def remaining(a,b):return capacity.get((a,b),0)-flow[a,b]+flow[b,a]
    while True:
        prev={src:None};todo=collections.deque([src])
        while todo and dst not in prev:
            a=todo.popleft()
            for b in sorted(adj[a]):
                if b not in prev and remaining(a,b)>0:prev[b]=a;todo.append(b)
        if dst not in prev:break
        b=dst
        while b!=src:
            a=prev[b]
            if (a,b) in capacity:flow[a,b]+=1
            else:flow[b,a]-=1
            b=a
        value+=1;check(value<=128)
    # Independent certificate checks: integral capacity, source/sink and
    # internal conservation, no residual path, cut matches achieved flow.
    check(all(k in capacity and n in (0,1) for k,n in flow.items() if n))
    net=collections.Counter()
    for (a,b),limit in capacity.items():
        n=flow[a,b];check(0<=n<=limit);net[a]+=n;net[b]-=n
    check(net[src]==value and net[dst]==-value)
    check(all(n==0 for a,n in net.items() if a not in (src,dst)))
    check(sum(n for (a,b),n in capacity.items() if a in prev and b not in prev)==value)
    return value

def count(nodes,edges,s,t):
    incoming=collections.Counter({n:0 for n in nodes});adj=collections.defaultdict(list)
    for p,step,c in edges:adj[p].append(c);incoming[c]+=1
    todo=collections.deque(sorted(n for n in nodes if not incoming[n]));n=0;paths=collections.Counter({s:1})
    while todo:
        p=todo.popleft();n+=1
        for c in adj[p]:
            if p!=t:paths[c]+=paths[p]
            incoming[c]-=1
            if not incoming[c]:todo.append(c)
    check(n==len(nodes));return paths[t]

def audit(q):
    check(type(q) is dict and set(q)=={'relationship_request','relationship_receipt_sha256'})
    pin=q['relationship_receipt_sha256'];check(type(pin) is str and re.fullmatch('[0-9a-f]{64}',pin) is not None)
    req=q['relationship_request'];r=actual(req)
    check(sha(canon(r))==pin and r['schema']=='pocket.lattice.l17.relationship_path_integrity.v1')
    nodes={d['dataset_id'] for d in req['graph']['datasets']};s=req['source_dataset_id'];t=req['target_dataset_id']
    declared={(p,st['step_id'],c) for st in req['graph']['steps'] for p in st['inputs'] for c in st['outputs']}
    seen={}
    for z in r['transition_statuses']:
        e=z['parent_dataset_id'],z['step_id'],z['child_dataset_id'];status=z['path_status']
        check(e not in seen and status in ('checked_pass','checked_fail','unreviewed'));seen[e]=status
    check(set(seen)==declared and len(seen)<=128 and len(nodes)<=32 and s!=t and s in nodes and t in nodes)
    passed={e for e,v in seen.items() if v=='checked_pass'}
    nofail={e for e,v in seen.items() if v!='checked_fail'}
    a=count(nodes,passed,s,t);b=count(nodes,nofail,s,t)
    check(count(nodes,declared,s,t)==int(r['all_declared_path_count']))
    check(a==int(r['path_counts']['all_checked_pass']) and b==a+int(r['path_counts']['unreviewed_only']))
    ca=max_disjoint(nodes,passed,s,t);cb=max_disjoint(nodes,nofail,s,t)
    check(ca<=a and cb<=b and ca<=cb and bool(ca)==bool(a) and bool(cb)==bool(b))
    return dict(schema='pocket.lattice.l17.relationship_support_bottleneck.v1',input_sha256=sha(canon(q)),relationship_receipt_sha256=pin,
        checked_pass=dict(path_count=str(a),maximum_disjoint_count=str(ca)),no_checked_failure=dict(path_count=str(b),maximum_disjoint_count=str(cb)),
        scope='Mathematical internally dataset-disjoint paths in explicit supplied relation masks; transition capacity one, original steps may be shared. No operational redundancy or actual lineage.',
        no_checked_failure_includes_unreviewed=True,actual_lineage_verified=False,operational_redundancy_verified=False,graph_modified=False)
def main():
    try:
        check(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_WIRE+1);check(len(raw)<=MAX_WIRE)
        result=audit(decode(raw))
    except (ValueError,TypeError,KeyError,UnicodeError,OverflowError,RecursionError,OSError,subprocess.SubprocessError):sys.stderr.buffer.write(ERROR);return 2
    sys.stdout.buffer.write(canon(result)+b'\n');return 0
if __name__=='__main__':raise SystemExit(main())
