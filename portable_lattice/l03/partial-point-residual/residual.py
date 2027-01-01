"""Exact conditional range-to-grid upper bound with explicitly partial supplied points."""
import collections
import datetime as dt
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
ROOT=Path(__file__).resolve().parents[3]
PINS=(
 ('portable_lattice/l03/grid_coverage.py',5739,'eaabd97615949c59808ada2d2c5e8a46a05a9d7432e96376df65b6c9d4696868'),
 ('portable_lattice/l03/range-point-reconciliation/reconcile.py',9532,'d1fe81d98b2c4f14b821a6f9dff42282c036d2e4688bba960ab2a228db820a5a'),
 ('portable_lattice/l03/uncertain-grid/uncertain_grid.py',5617,'a7e58dac28f4e411748331f876db8c039bb73307838145ab890f5ae6e68f3f22'),
 ('portable_lattice/l03/verified-grid-entry/verified_entry.py',2840,'7d95b7733f0fff2569232aa0830ee1cb252928dec30ca9525f479716c8820be8'),
)
MAX_WIRE=1048576
ERROR=b'{"error":"INVALID_INPUT"}\n'
def check(v):
    if not v:raise ValueError('invalid residual request')
def exact(v,ks):check(type(v) is dict and set(v)==set(ks))
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def pin(v):check(type(v) is str and re.fullmatch('[0-9a-f]{64}',v) is not None);return v
def pairs(values):
    d={}
    for k,v in values:check(k not in d);d[k]=v
    return d
def integer(s):check(len(s)<=10);return int(s)
def bad(_):raise ValueError('integer metadata only')
def decode(b):return json.loads(b.decode('utf-8','strict'),object_pairs_hook=pairs,parse_int=integer,parse_float=bad,parse_constant=bad)
def utc(x):
    check(type(x) is str)
    m=re.fullmatch(r'([0-9]{4})-([0-9]{2})-([0-9]{2})T([0-9]{2}):([0-9]{2}):([0-9]{2})Z',x);check(m is not None)
    return dt.datetime(*(int(y) for y in m.groups()),tzinfo=dt.timezone.utc)
def fmt(t):return t.isoformat(timespec='seconds').replace('+00:00','Z')
def sec(x):return x.days*86400+x.seconds

def actual(rr,rpin,kr,kpin):
    held=[]
    for rel,n,h in PINS:
        p=ROOT/rel;check(not p.is_symlink() and not p.parent.is_symlink())
        with p.open('rb') as f:d=f.read(n+1)
        check(len(d)==n and sha(d)==h);held.append((rel,d))
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        for rel,d in held:
            p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(d)
        # Literal A full range and actual B known-only reconciliation.
        # Both recursively use exact checked source buffers and fixed paths.
        def call(index,q,digest,limit):
            raw=json.dumps(q,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode('utf-8')
            check(len(raw)<=limit)
            r=subprocess.run([sys.executable,'-I','-B',str(root/PINS[index][0])],input=raw,capture_output=True,timeout=60,cwd=td,env={'PATH':'/usr/bin:/bin','LC_ALL':'C','TZ':'UTC'})
            check(r.returncode==0 and not r.stderr and len(r.stdout)<=1048576 and sha(r.stdout)==digest)
            return decode(r.stdout)
        return call(3,rr,rpin,262144),call(1,kr,kpin,524288)

def maximum(edges,excluded=None):
    # Iterative alternating BFS. Return only cardinality; verify a
    # matching and equal-size vertex cover separately, no assignments output.
    match={};back={}
    for i in range(len(edges)):
        todo=collections.deque([i]);seen={i};via={};finish=None
        while todo and finish is None:
            a=todo.popleft()
            for j in edges[a]:
                if j==excluded or j in via:continue
                via[j]=a
                if j not in back:finish=j;break
                other=back[j]
                if other not in seen:seen.add(other);todo.append(other)
        while finish is not None:
            a=via[finish];old=match.get(a);match[a]=finish;back[finish]=a;finish=old
    check(len(match)==len(back)==len(set(match.values())) and all(j in edges[i] and j!=excluded for i,j in match.items()))
    left=set(range(len(edges)))-set(match);right=set();todo=collections.deque(sorted(left))
    while todo:
        i=todo.popleft()
        for j in edges[i]:
            if j==excluded or match.get(i)==j or j in right:continue
            right.add(j)
            check(j in back)  # otherwise augmenting path contradicts maximum
            other=back[j]
            if other not in left:left.add(other);todo.append(other)
    coverleft=set(range(len(edges)))-left
    check(all(i in coverleft or j in right for i,es in enumerate(edges) for j in es if j!=excluded))
    check(len(coverleft)+len(right)==len(match))
    return len(match)

def audit(q):
    exact(q,('range_request','range_stdout_sha256','roster_points','known_reconciliation_request','known_reconciliation_stdout_sha256'))
    rr=q['range_request'];rp=pin(q['range_stdout_sha256']);kr=q['known_reconciliation_request'];kp=pin(q['known_reconciliation_stdout_sha256'])
    exact(rr,('start','end','step_seconds','observations'));exact(kr,('range_request','range_stdout_sha256','supplied_points','point_stdout_sha256'))
    begin,finish=utc(rr['start']),utc(rr['end']);step=rr['step_seconds'];check(finish>=begin and type(step) is int and 1<=step<=31622400)
    duration=sec(finish-begin);n=(duration+step-1)//step;check(n<=64)
    declared=rr['observations'];roster=q['roster_points'];check(type(declared) is list and type(roster) is list and len(declared)==len(roster)<=64)
    grid=[begin+dt.timedelta(seconds=i*step) for i in range(n)];ids=[];declarations={};edges={}
    for row in declared:
        exact(row,('id','earliest','end_exclusive'));i=row['id']
        check(type(i) is str and i.strip() and len(i.encode('utf-8','strict'))<=128 and i not in declarations)
        a,b=utc(row['earliest']),utc(row['end_exclusive']);check(a<b)
        ids.append(i);declarations[i]=(a,b);edges[i]=[j for j,t in enumerate(grid) if a<=t<b]
    points={}
    for row in roster:
        exact(row,('id','timestamp'));i=row['id'];v=row['timestamp']
        check(type(i) is str and i in declarations and i not in points)
        if v is not None:
            t=utc(v);a,b=declarations[i];check(a<=t<b)
        points[i]=v
    check(set(points)==set(ids))
    known=[i for i in ids if points[i] is not None];unknown=[i for i in ids if points[i] is None];known_set=set(known)
    expected_known=dict(rr,observations=[r for r in declared if r['id'] in known_set])
    check(kr['range_request']==expected_known and kr['supplied_points']==[dict(id=i,timestamp=points[i]) for i in known])
    full,b=actual(rr,rp,kr,kp)
    check(full['schema']=='pocket.lattice.l03.uncertain_grid.v1' and full['input_sha256']==sha(canon(rr)) and full['expected_buckets']==n and full['total_observations']==len(ids))
    check([r['id'] for r in full['observations']]==ids and [r['feasible_bucket_indices'] for r in full['observations']]==[edges[i] for i in ids])
    check(b['schema']=='pocket.lattice.l03.range_point_reconciliation.v1' and b['input_sha256']==sha(canon(kr)) and b['declared_roster_count']==len(known))
    check(b['range_stdout_sha256']==kr['range_stdout_sha256'] and b['point_stdout_sha256']==kr['point_stdout_sha256'])
    hit=collections.Counter();off=outside=0
    for i in known:
        t=utc(points[i])
        if t<begin or t>=finish:outside+=1;continue
        j,r=divmod(sec(t-begin),step)
        if r:off+=1
        else:check(j in edges[i]);hit[j]+=1
    known_count=len(hit);dups=sum(hit.values())-known_count
    bc=b['counts'];check(bc['supplied_distinct_on_grid']==known_count and bc['expected_buckets']==n and bc['off_grid_observations']==off and bc['out_of_window_observations']==outside and bc['duplicate_on_grid_observations']==dups)
    check(known_count+dups+off+outside==len(known))
    unconditional=maximum([edges[i] for i in ids]);check(unconditional==full['maximum_distinct_coverage'])
    residual=[[j for j in edges[i] if j not in hit] for i in unknown]
    k=maximum(residual);conditional=known_count+k
    check(conditional<=unconditional<=n and k<=len(unknown))
    connected={j for es in residual for j in es};status=collections.Counter()
    for j in range(n):
        if j in hit:continue
        without=maximum(residual,j)
        check(without in (k,k-1))
        c='uncoverable_by_unresolved' if j not in connected else 'forced_at_residual_maximum' if without<k else 'optional_at_residual_maximum'
        status[c]+=1
    check(sum(status.values())==n-known_count)
    counts=dict(expected_buckets=n,known_distinct_on_grid=known_count,known_missing_buckets=n-known_count,
       unconditional_maximum_distinct=unconditional,maximum_additional_distinct=k,conditional_maximum_distinct=conditional,
       conditional_shortfall_from_unconditional=unconditional-conditional,conditional_missing_at_maximum=n-conditional,
       residual_bucket_status_counts={c:status[c] for c in ('forced_at_residual_maximum','optional_at_residual_maximum','uncoverable_by_unresolved')})
    return dict(schema='pocket.lattice.l03.partial_point_residual.v1',input_sha256=sha(canon(q)),range_stdout_sha256=rp,known_reconciliation_stdout_sha256=kp,
      known_roster_count=len(known),unknown_roster_count=len(unknown),counts=counts,
      known_classification=dict(duplicate_on_grid_observations=dups,off_grid_observations=off,out_of_window_observations=outside),
      known_fraction=dict(numerator=known_count,denominator=n) if n else None,conditional_ceiling_fraction=dict(numerator=conditional,denominator=n) if n else None,
      scope='Explicit supplied timestamps fixed; null denotes unresolved declared timestamp only. Residual is mathematical additional distinct grid matching, not actual time, recovered evidence, physical occupancy bound or source truth.',
      actual_timestamps_inferred=False,source_truth_verified=False,assignment_selected=False)
def main():
    try:
        check(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_WIRE+1);check(len(raw)<=MAX_WIRE)
        out=canon(audit(decode(raw)))+b'\n';check(len(out)<=262144)
    except (ValueError,KeyError,TypeError,UnicodeError,IndexError,OverflowError,RecursionError,OSError,subprocess.SubprocessError):sys.stderr.buffer.write(ERROR);return 2
    sys.stdout.buffer.write(out);return 0
if __name__=='__main__':raise SystemExit(main())
