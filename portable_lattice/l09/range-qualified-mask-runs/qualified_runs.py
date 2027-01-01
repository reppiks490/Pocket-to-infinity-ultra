"""Partition declared masked runs by mathematical range membership classes."""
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
 ('portable_lattice/l09/capacity-envelope/envelope.py',9560,'787855d000eb5aae2b61aef1f2a330a9ea8aa6397724c2bb4cf3898d1d9eeb89'),
 ('portable_lattice/l09/grid-envelope-alignment/grid_envelope_alignment.py',12731,'9e387e51dad3521b2e50b38f471807972b8550658b9e098c8ed9d483bbc5b512'),
 ('portable_lattice/l09/interval_ledger.py',6380,'8df39a633a64d242854058cd0f004b2c0f708e3bd6f6c40b4a55ea3da1b98309'),
 ('portable_lattice/l09/masked-envelope-runs/masked_runs.py',8824,'4fc4d3a2cd171db00f6fc07baa8049bb891ea03eb1341b092004e98a5cec3366'),
)
MAX_WIRE=1049600
CLASSES=('forced','optional')
STATUS=('guaranteed_overload','possible_only_overload','no_overload_possible','unknown')
ERROR=b'{"error":"INVALID_INPUT"}\n'
def check(v):
    if not v:raise ValueError('invalid range-qualified mask')
def exact(v,keys):check(type(v) is dict and set(v)==set(keys))
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def obj(pairs):
    d={}
    for k,v in pairs:check(k not in d);d[k]=v
    return d
def integer(s):check(s!='-0' and len(s)<=11);return int(s)
def bad(_):raise ValueError('integer metadata only')
def decode(b):return json.loads(b.decode('utf-8','strict'),object_pairs_hook=obj,parse_int=integer,parse_float=bad,parse_constant=bad)
def digest(v):check(type(v) is str and re.fullmatch('[0-9a-f]{64}',v) is not None);return v
def utc(x):
    check(type(x) is str)
    m=re.fullmatch(r'([0-9]{4})-([0-9]{2})-([0-9]{2})T([0-9]{2}):([0-9]{2}):([0-9]{2})Z',x);check(m is not None)
    return dt.datetime(*(int(v) for v in m.groups()),tzinfo=dt.timezone.utc)
def sec(x):return x.days*86400+x.seconds
def actual(br,mr,bpin,mpin,projected):
    held=[]
    for p,n,h in PINS:
        path=ROOT/p;check(not path.is_symlink() and not path.parent.is_symlink())
        with path.open('rb') as f:b=f.read(n+1)
        check(len(b)==n and sha(b)==h);held.append((p,b))
    hr=mr['alignment_request']
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        for p,b in held:
            path=root/p;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(b)
        # Five literal, fixed calls. No request-selected paths or names.
        def call(i,q,pin,limit):
            # H/M canonical ASCII request, B/A permit UTF8 but use same
            # canonical representation to preserve deterministic limits.
            b=canon(q);check(len(b)<=limit)
            p=subprocess.run([sys.executable,'-I','-B',str(root/PINS[i][0])],input=b,capture_output=True,timeout=60,cwd=td,env={'PATH':'/usr/bin:/bin','LC_ALL':'C','TZ':'UTC'})
            check(p.returncode==0 and not p.stderr and len(p.stdout)<=1048576 and sha(p.stdout)==digest(pin))
            return decode(p.stdout)
        b=call(1,br,bpin,524288);m=call(7,mr,mpin,525312)
        a=call(3,br['range_request'],br['range_stdout_sha256'],262144)
        p=call(0,projected,br['point_stdout_sha256'],1048576)
        h=call(5,hr,mr['h_stdout_sha256'],524288)
        check(sha(canon(p))==hr['grid']['receipt_sha256'])
        return b,m,a,p,h

def intervals(cells,eligible):
    out=[]
    for l,h,c,s in cells:
        if not eligible(c,s):continue
        if out and out[-1]['end_offset_seconds']==l:
            out[-1]['end_offset_seconds']=h;out[-1]['duration_seconds']=h-out[-1]['start_offset_seconds']
        else:out.append(dict(start_offset_seconds=l,end_offset_seconds=h,duration_seconds=h-l))
    return out

def summarize(cells,c,allowed,known,thresholds):
    runs=intervals(cells,lambda a,s:a==c and s in allowed)
    d=sum(x['duration_seconds'] for x in runs);check(d<=known)
    return dict(runs=runs,run_count=len(runs),total_duration_seconds=d,longest_run_seconds=max([x['duration_seconds'] for x in runs],default=0),
       duration_fraction=dict(numerator=d,denominator=known) if known else None,
       thresholds=[dict(minimum_duration_seconds=t,qualifying_run_count=sum(x['duration_seconds']>=t for x in runs),qualifying_duration_seconds=sum(x['duration_seconds'] for x in runs if x['duration_seconds']>=t)) for t in thresholds])

def audit(q):
    exact(q,('reconciliation_request','reconciliation_stdout_sha256','masked_runs_request','masked_runs_stdout_sha256'))
    br=q['reconciliation_request'];mr=q['masked_runs_request']
    bp=digest(q['reconciliation_stdout_sha256']);mp=digest(q['masked_runs_stdout_sha256'])
    exact(br,('range_request','range_stdout_sha256','supplied_points','point_stdout_sha256'))
    exact(mr,('alignment_request','h_stdout_sha256','minimum_duration_seconds'))
    rr=br['range_request'];exact(rr,('start','end','step_seconds','observations'))
    ids=[];points={}
    check(type(rr['observations']) is list and len(rr['observations'])<=64 and type(br['supplied_points']) is list and len(br['supplied_points'])==len(rr['observations']))
    for row in rr['observations']:
        exact(row,('id','earliest','end_exclusive'));i=row['id'];check(type(i) is str and i not in ids);ids.append(i)
    for row in br['supplied_points']:
        exact(row,('id','timestamp'));i=row['id'];check(type(i) is str and i in ids and i not in points);points[i]=row['timestamp']
    check(set(points)==set(ids))
    projected={k:rr[k] for k in ('start','end','step_seconds')};projected['observations']=[points[i] for i in ids]
    hr=mr['alignment_request'];check(hr['grid']['request']==projected and hr['mask']=='unique_on_grid_only')
    b,m,a,p,h=actual(br,mr,bp,mp,projected)
    check(b['schema']=='pocket.lattice.l03.range_point_reconciliation.v1' and m['schema']=='pocket.lattice.l09.masked_envelope_runs.v1' and a['schema']=='pocket.lattice.l03.uncertain_grid.v1' and h['schema']=='pocket.lattice.l09.grid_envelope_alignment.v1')
    check(b['input_sha256']==sha(canon(br)) and b['range_stdout_sha256']==br['range_stdout_sha256'] and b['point_stdout_sha256']==br['point_stdout_sha256'] and m['h_stdout_sha256']==mr['h_stdout_sha256'] and m['request_sha256']==sha(canon(mr)))
    begin=utc(projected['start']);n=sec(utc(projected['end'])-begin);step=projected['step_seconds'];check(0<=n<2**31 and type(step) is int and step>0)
    nb=(n+step-1)//step;check(nb<=64 and nb==a['expected_buckets']==p['expected_buckets']==b['counts']['expected_buckets'])
    hits=collections.Counter()
    for stamp in projected['observations']:
        offset=sec(utc(stamp)-begin)
        if 0<=offset<n and offset%step==0:hits[offset//step]+=1
    status=[]
    for i,z in enumerate(a['buckets']):
        check(z['index']==i and z['status'] in (*CLASSES,'uncoverable'))
        status.append(z['status'])
    check(len(status)==nb and len(hits)==p['observed_buckets']==b['counts']['supplied_distinct_on_grid'] and all(status[i]!='uncoverable' for i in hits))
    for c in (*CLASSES,'uncoverable'):
        check(b['counts']['range_status_counts'][c]==dict(supplied_observed=sum(i in hits and s==c for i,s in enumerate(status)),not_supplied_observed=sum(i not in hits and s==c for i,s in enumerate(status))))
    # Derive independent real supplied unique label mask and declared
    # clipped elementary cells, never use uncertain A witness locations.
    env=hr['envelope']['request'];check(env['window']==[0,n])
    cuts={0,n}|{i*step for i in range(nb)}
    for x in env['intervals']:
        lo,hi=max(0,x['start']),min(n,x['end'])
        if lo<hi:cuts.update((lo,hi))
    for x in env['schedule']:cuts.update((x['start'],x['end']))
    cut=sorted(cuts);check(len(cut)-1<=512)
    cells=[];full=[]
    for l,u in zip(cut,cut[1:]):
        i=l//step;check(0<=i<nb and l<u<=min(n,(i+1)*step))
        g='unique_on_grid' if hits[i]==1 else 'duplicate_on_grid' if hits[i]>1 else 'missing_on_grid'
        c=status[i] if hits[i]==1 else 'outside'
        d=sum(x['weight'] for x in env['intervals'] if x['start']<=l<x['end'])
        spans=[x for x in env['schedule'] if x['start']<=l<x['end']];check(len(spans)<=1)
        cap=dict(min=spans[0]['min_capacity'],max=spans[0]['max_capacity']) if spans else None
        s='unknown' if cap is None else 'guaranteed_overload' if d>cap['max'] else 'possible_only_overload' if d>cap['min'] else 'no_overload_possible'
        cells.append((l,u,c,s));full.append(dict(start_offset_seconds=l,end_offset_seconds=u,bucket_ordinal=i,grid_class=g,envelope_status=s,declared_load=d,capacity_bounds=cap))
    check(full==h['cells'])
    allowed=({'guaranteed_overload'},{'guaranteed_overload','possible_only_overload'})
    names=('guaranteed_runs','possible_envelope_runs')
    thresholds=mr['minimum_duration_seconds'];out={}
    for c in CLASSES:
        known=sum(u-l for l,u,z,s in cells if z==c and s!='unknown');unknown=sum(u-l for l,u,z,s in cells if z==c and s=='unknown')
        out[c]=dict(known_duration_seconds=known,unknown_duration_seconds=unknown)
        for name,perm in zip(names,allowed):out[c][name]=summarize(cells,c,perm,known,thresholds)
    check(sum(x['known_duration_seconds'] for x in out.values())==m['known_unique_duration_seconds'] and sum(x['unknown_duration_seconds'] for x in out.values())==m['unknown_unique_duration_seconds'])
    for name,perm in zip(names,allowed):
        whole=intervals(cells,lambda c,s:c in CLASSES and s in perm)
        check(whole==[{k:r[k] for k in ('start_offset_seconds','end_offset_seconds','duration_seconds')} for r in m[name]['runs']])
        check(sum(x[name]['total_duration_seconds'] for x in out.values())==m[name]['total_duration_seconds'])
    return dict(schema='pocket.lattice.l09.range_qualified_mask_runs.v1',input_sha256=sha(canon(q)),reconciliation_stdout_sha256=bp,masked_runs_stdout_sha256=mp,
      range_counts=b['counts'],by_range_status=out,scope='Only explicit unique supplied grid labels, subdivided by mathematical maximum-matching membership; declared envelope statuses, not measured quality, actual capacity or realized overload.',
      actual_timestamps_inferred=False,actual_capacity_measured=False,actual_load_measured=False,actual_overload_episode_inferred=False,source_completeness_verified=False)
def main():
    try:
        check(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_WIRE+1);check(len(raw)<=MAX_WIRE);v=audit(decode(raw));out=canon(v)+b'\n';check(len(out)<=MAX_WIRE)
    except (ValueError,TypeError,KeyError,IndexError,UnicodeError,OverflowError,RecursionError,OSError,subprocess.SubprocessError):sys.stderr.buffer.write(ERROR);return 2
    sys.stdout.buffer.write(out);return 0
if __name__=='__main__':raise SystemExit(main())
