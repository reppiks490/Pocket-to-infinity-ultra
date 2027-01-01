"""Verify explicitly nominated syntactic route families; never choose routes."""
import collections
import hashlib
import itertools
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
 ('portable_lattice/l17/relationship-support-bottleneck/bottleneck.py',7320,'52b0fe7f796b212c2ebae7ff53bc83a965bc290827017ec7431963d95861abcc'),
)
MAX_WIRE=1048576
ERROR=b'{"error":"INVALID_INPUT"}\n'
LABELS=('all_checked_pass','failure_only','unreviewed_only','failure_and_unreviewed')
def check(v):
    if not v:raise ValueError('invalid nominated family')
def exact(v,ks):check(type(v) is dict and set(v)==set(ks))
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(v):return hashlib.sha256(canon(v)).hexdigest()
def digest(v):check(type(v) is str and re.fullmatch('[0-9a-f]{64}',v) is not None);return v
def pairs(values):
    d={}
    for k,v in values:check(k not in d);d[k]=v
    return d
def integer(s):check(len(s)<=17);return int(s)
def real(s):
    v=float(s);check(math.isfinite(v));return v
def bad(_):raise ValueError('invalid numeric constant')
def decode(b):return json.loads(b.decode('utf-8','strict'),object_pairs_hook=pairs,parse_int=integer,parse_float=real,parse_constant=bad)
def actual(req,pin):
    held=[]
    for rel,n,h in PINS:
        p=ROOT/rel;check(not p.is_symlink() and not p.parent.is_symlink())
        with p.open('rb') as f:b=f.read(n+1)
        check(len(b)==n and hashlib.sha256(b).hexdigest()==h);held.append((rel,b))
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        for rel,b in held:
            p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
        # Literal reviewed B and G only, no caller path or generic dispatch.
        def call(index,q,pin):
            raw=json.dumps(q,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode('utf-8')
            check(len(raw)<=524288)
            r=subprocess.run([sys.executable,'-I','-B',str(root/PINS[index][0])],input=raw,capture_output=True,timeout=60,cwd=td,env={'PATH':'/usr/bin:/bin','LC_ALL':'C','TZ':'UTC'})
            check(r.returncode==0 and not r.stderr and len(r.stdout)<=262144)
            v=decode(r.stdout);check(canon(v)+b'\n'==r.stdout and sha(v)==pin);return v
        return call(3,req,pin),call(2,req['relationship_request'],digest(req['relationship_receipt_sha256']))

def summary(items):
    sharedn=sharede=shareds=conflicts=0
    for a,b in itertools.combinations(items,2):
        n=bool(a['inner']&b['inner']);e=bool(a['edges']&b['edges']);s=bool(a['steps']&b['steps'])
        sharedn+=n;sharede+=e;shareds+=s;conflicts+=n or e
    return dict(nominated_count=len(items),conflicting_pair_count=conflicts,shared_internal_dataset_pair_count=sharedn,
      shared_transition_pair_count=sharede,shared_original_step_pair_count=shareds,internally_dataset_disjoint=not conflicts)
def qualified(items,maximum):
    r=summary(items);k=int(maximum);check(str(k)==maximum and 0<=k<=128)
    if r['internally_dataset_disjoint']:
        check(len(items)<=k)
        gap=str(k-len(items));attains=len(items)==k
    else:gap=None;attains=None
    return dict(r,maximum_disjoint_count=maximum,shortfall=gap,attains_maximum=attains,has_nominated_routes=bool(items))

def audit(q):
    exact(q,('bottleneck_request','bottleneck_receipt_sha256','routes'))
    req=q['bottleneck_request'];exact(req,('relationship_request','relationship_receipt_sha256'))
    pin=digest(q['bottleneck_receipt_sha256']);b,g=actual(req,pin)
    check(b['schema']=='pocket.lattice.l17.relationship_support_bottleneck.v1' and g['schema']=='pocket.lattice.l17.relationship_path_integrity.v1')
    check(b['relationship_receipt_sha256']==req['relationship_receipt_sha256'] and b['input_sha256']==sha(req))
    gr=req['relationship_request'];source=gr['source_dataset_id'];target=gr['target_dataset_id']
    nodes={d['dataset_id'] for d in gr['graph']['datasets']}
    declared={(p,s['step_id'],c) for s in gr['graph']['steps'] for p in s['inputs'] for c in s['outputs']}
    statuses={}
    for z in g['transition_statuses']:
        e=z['parent_dataset_id'],z['step_id'],z['child_dataset_id']
        check(e not in statuses and z['path_status'] in ('checked_pass','checked_fail','unreviewed'))
        statuses[e]=z['path_status']
    check(set(statuses)==declared and len(declared)<=128 and len(nodes)<=32 and source!=target and source in nodes and target in nodes)
    routes=q['routes'];check(type(routes) is list and 1<=len(routes)<=8)
    seen=set();items=[];records=[]
    for ordinal,route in enumerate(routes):
        check(type(route) is list and 1<=len(route)<=31)
        previous=source;visited={source};path=[];flags=collections.Counter()
        for z in route:
            exact(z,('parent_dataset_id','step_id','child_dataset_id'));e=z['parent_dataset_id'],z['step_id'],z['child_dataset_id']
            check(all(type(x) is str for x in e) and e in declared and e[0]==previous and e[2] not in visited)
            previous=e[2];visited.add(previous);path.append(e);flags[statuses[e]]+=1
        check(previous==target and tuple(path) not in seen);seen.add(tuple(path))
        label=LABELS[(1 if flags['checked_fail'] else 0)|(2 if flags['unreviewed'] else 0)]
        items.append(dict(inner=visited-{source,target},edges=set(path),steps={e[1] for e in path},label=label))
        records.append(dict(route_ordinal=ordinal,transition_count=len(path),evidence_class=label,
           transition_evidence_counts={k:flags[k] for k in ('checked_pass','checked_fail','unreviewed')}))
    passitems=[z for z in items if z['label']=='all_checked_pass'];nofail=[z for z in items if z['label'] in ('all_checked_pass','unreviewed_only')]
    counts=collections.Counter(z['label'] for z in items)
    check(all(counts[x]<=int(g['path_counts'][x]) for x in LABELS))
    return dict(schema='pocket.lattice.l17.nominated_route_family.v1',input_sha256=sha(q),bottleneck_receipt_sha256=pin,
       relationship_receipt_sha256=req['relationship_receipt_sha256'],routes=records,
       all_nominated=summary(items),checked_pass=qualified(passitems,b['checked_pass']['maximum_disjoint_count']),
       no_checked_failure=qualified(nofail,b['no_checked_failure']['maximum_disjoint_count']),evidence_class_counts={x:counts[x] for x in LABELS},
       scope='Only explicitly nominated syntactic routes and supplied relationship masks; mathematical internal dataset disjointness, original steps can be shared. No route selection or real lineage.',
       route_selection_performed=False,graph_modified=False,actual_lineage_verified=False,operational_redundancy_verified=False)
def main():
    try:
        check(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_WIRE+1);check(len(raw)<=MAX_WIRE)
        out=canon(audit(decode(raw)))+b'\n';check(len(out)<=262144)
    except (ValueError,TypeError,KeyError,IndexError,UnicodeError,OverflowError,RecursionError,OSError,subprocess.SubprocessError):sys.stderr.buffer.write(ERROR);return 2
    sys.stdout.buffer.write(out);return 0
if __name__=='__main__':raise SystemExit(main())
