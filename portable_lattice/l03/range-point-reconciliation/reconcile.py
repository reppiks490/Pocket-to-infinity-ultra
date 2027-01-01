"""Reconcile explicit supplied UTC points with declared uncertain ranges."""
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
 ('portable_lattice/l03/uncertain-grid/uncertain_grid.py',5617,'a7e58dac28f4e411748331f876db8c039bb73307838145ab890f5ae6e68f3f22'),
 ('portable_lattice/l03/verified-grid-entry/verified_entry.py',2840,'7d95b7733f0fff2569232aa0830ee1cb252928dec30ca9525f479716c8820be8'),
)
MAX_WIRE=524288
ERROR=b'{"error":"INVALID_INPUT"}\n'
def check(x):
    if not x:raise ValueError('invalid reconciliation')
def exact(v,keys):check(type(v) is dict and set(v)==set(keys))
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def obj(pairs):
    out={}
    for k,v in pairs:check(k not in out);out[k]=v
    return out
def integer(s):check(len(s)<=10);return int(s)
def bad(_):raise ValueError('integer metadata only')
def decode(b):return json.loads(b.decode('utf-8','strict'),object_pairs_hook=obj,parse_int=integer,parse_float=bad,parse_constant=bad)
def timestamp(x):
    check(type(x) is str)
    m=re.fullmatch(r'([0-9]{4})-([0-9]{2})-([0-9]{2})T([0-9]{2}):([0-9]{2}):([0-9]{2})Z',x)
    check(m is not None)
    return dt.datetime(*(int(y) for y in m.groups()),tzinfo=dt.timezone.utc)
def fmt(x):return x.isoformat(timespec='seconds').replace('+00:00','Z')
def sec(x):return x.days*86400+x.seconds

def actual(range_request,point_request,range_pin,point_pin):
    buffers=[]
    for rel,n,h in PINS:
        p=ROOT/rel;check(not p.is_symlink() and not p.parent.is_symlink())
        with p.open('rb') as f:b=f.read(n+1)
        check(len(b)==n and sha(b)==h);buffers.append((rel,b))
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        for rel,b in buffers:
            p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
        # Two fixed executables only, each from the same checked buffers.
        def invoke(rel,q,pin,limit):
            raw=json.dumps(q,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode('utf-8')
            check(len(raw)<=limit)
            r=subprocess.run([sys.executable,'-I','-B',str(root/rel)],input=raw,capture_output=True,timeout=30,cwd=td,env={'PATH':'/usr/bin:/bin','LC_ALL':'C','TZ':'UTC'})
            check(r.returncode==0 and not r.stderr and len(r.stdout)<=1048576 and sha(r.stdout)==pin)
            return decode(r.stdout)
        return invoke(PINS[2][0],range_request,range_pin,262144),invoke(PINS[0][0],point_request,point_pin,1048576)

def maximum(edges,n,excluded=None):
    # Independent iterative BFS on alternating graph, one augmentation
    # per start. No recursive matching as in historical A.
    match={};by_bucket={}
    for i in range(len(edges)):
        pred={i:None};via={};todo=collections.deque([i]);end=None
        while todo and end is None:
            a=todo.popleft()
            for j in edges[a]:
                if j==excluded or j in via:continue
                via[j]=a
                if j not in by_bucket:end=j;break
                next_i=by_bucket[j]
                if next_i not in pred:pred[next_i]=j;todo.append(next_i)
        if end is not None:
            j=end
            while j is not None:
                a=via[j];previous=match.get(a)
                match[a]=j;by_bucket[j]=a;j=previous
    check(len(match)==len(by_bucket) and len(match)<=n)
    return len(match)

def audit(q):
    exact(q,('range_request','range_stdout_sha256','supplied_points','point_stdout_sha256'))
    for pin in (q['range_stdout_sha256'],q['point_stdout_sha256']):check(type(pin) is str and re.fullmatch('[0-9a-f]{64}',pin) is not None)
    rr=q['range_request'];exact(rr,('start','end','step_seconds','observations'))
    begin,finish=timestamp(rr['start']),timestamp(rr['end']);step=rr['step_seconds']
    check(finish>=begin and type(step) is int and 1<=step<=31622400)
    duration=sec(finish-begin);n=(duration+step-1)//step;check(n<=64)
    declared=rr['observations'];supplied=q['supplied_points']
    check(type(declared) is list and type(supplied) is list and len(declared)==len(supplied)<=64)
    grid=[begin+dt.timedelta(seconds=i*step) for i in range(n)]
    ranges={};ids=[];edges=[]
    for row in declared:
        exact(row,('id','earliest','end_exclusive'));i=row['id']
        check(type(i) is str and i.strip() and len(i.encode('utf-8','strict'))<=128 and i not in ranges)
        a,b=timestamp(row['earliest']),timestamp(row['end_exclusive']);check(a<b)
        ranges[i]=(a,b);ids.append(i);edges.append([j for j,t in enumerate(grid) if a<=t<b])
    points={}
    for row in supplied:
        exact(row,('id','timestamp'));i=row['id']
        check(type(i) is str and i in ranges and i not in points)
        v=timestamp(row['timestamp']);a,b=ranges[i];check(a<=v<b);points[i]=row['timestamp']
    check(set(points)==set(ids))
    # Identity is caller literal only. Root input uses declared roster order.
    pr={k:rr[k] for k in ('start','end','step_seconds')};pr['observations']=[points[i] for i in ids]
    a,p=actual(rr,pr,q['range_stdout_sha256'],q['point_stdout_sha256'])
    check(a['schema']=='pocket.lattice.l03.uncertain_grid.v1' and a['actual_timestamps_inferred'] is False and a['expected_buckets']==n and a['total_observations']==len(ids))
    check(a['input_sha256']==sha(canon(rr)))
    check([r['id'] for r in a['observations']]==ids and [r['feasible_bucket_indices'] for r in a['observations']]==edges)
    k=maximum(edges,n)
    check(k==a['maximum_distinct_coverage'])
    connected=set(j for es in edges for j in es)
    statuses=[]
    for j,t in enumerate(grid):
        without=maximum(edges,n,j)
        status='uncoverable' if j not in connected else 'forced' if without<k else 'optional'
        check(a['buckets'][j]==dict(index=j,grid_timestamp=fmt(t),status=status,maximum_without_bucket=without));statuses.append(status)
    check(len(a['buckets'])==n)
    hit=collections.Counter();off=collections.Counter();outside=collections.Counter()
    for i,es in zip(ids,edges):
        s=points[i];v=timestamp(s)
        if v<begin or v>=finish:outside[s,'before_start' if v<begin else 'at_or_after_end']+=1;continue
        j,r=divmod(sec(v-begin),step)
        if r:off[s]+=1
        else:check(j in es);hit[j]+=1
    observed=len(hit);dups=sum(hit.values())-observed;check(observed<=k)
    def boundary(j):return fmt(begin+dt.timedelta(seconds=min(duration,j*step)))
    gaps=[];next_bucket=0
    for j in sorted(hit):
        if j>next_bucket:gaps.append(dict(start=boundary(next_bucket),end=boundary(j),buckets=j-next_bucket))
        next_bucket=j+1
    if next_bucket<n:gaps.append(dict(start=boundary(next_bucket),end=boundary(n),buckets=n-next_bucket))
    actual_projection=dict(schema='pocket.lattice.l03.utc_grid_coverage.v1',observation_only=True,start=rr['start'],end=rr['end'],step_seconds=step,
        expected_buckets=n,observed_buckets=observed,missing_buckets=n-observed,observed_fraction=dict(numerator=observed,denominator=n) if n else None,total_observations=len(ids),
        duplicate_on_grid_observations=dups,off_grid_observations=sum(off.values()),out_of_window_observations=sum(outside.values()),
        observed_points=[dict(timestamp=boundary(j),count=hit[j]) for j in sorted(hit)],off_grid_points=[dict(timestamp=s,count=v) for s,v in sorted(off.items())],
        out_of_window_points=[dict(timestamp=s,count=v,side=side) for (s,side),v in sorted(outside.items())],gap_ranges=gaps)
    check(p==actual_projection and observed+dups+sum(off.values())+sum(outside.values())==len(ids))
    status_counts={s:dict(supplied_observed=sum(c==s and i in hit for i,c in enumerate(statuses)),not_supplied_observed=sum(c==s and i not in hit for i,c in enumerate(statuses))) for s in ('forced','optional','uncoverable')}
    check(status_counts['uncoverable']['supplied_observed']==0)
    counts=dict(expected_buckets=n,maximum_distinct_coverage=k,supplied_distinct_on_grid=observed,shortfall_from_maximum=k-observed,
        duplicate_on_grid_observations=dups,off_grid_observations=sum(off.values()),out_of_window_observations=sum(outside.values()),range_status_counts=status_counts)
    return dict(schema='pocket.lattice.l03.range_point_reconciliation.v1',input_sha256=sha(canon(q)),range_stdout_sha256=q['range_stdout_sha256'],
        point_stdout_sha256=q['point_stdout_sha256'],counts=counts,declared_roster_count=len(ids),
        supplied_fraction=dict(numerator=observed,denominator=n) if n else None,maximum_fraction=dict(numerator=k,denominator=n) if n else None,
        scope='Explicit supplied points and caller declared ranges only; forced means among maximum matchings, not an actual observation. No source truth or evidence completeness.',
        actual_timestamps_inferred=False,source_truth_verified=False)
def main():
    try:
        check(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_WIRE+1);check(len(raw)<=MAX_WIRE);v=audit(decode(raw))
    except (ValueError,TypeError,KeyError,UnicodeError,OverflowError,RecursionError,OSError,subprocess.SubprocessError):sys.stderr.buffer.write(ERROR);return 2
    sys.stdout.buffer.write(canon(v)+b'\n');return 0
if __name__=='__main__':raise SystemExit(main())
