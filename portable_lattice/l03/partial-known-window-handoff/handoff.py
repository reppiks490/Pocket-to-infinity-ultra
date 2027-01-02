"""Join exact partial-point and known-only declared window evidence, without imputation."""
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
 ('portable_lattice/l09/range-qualified-mask-runs/qualified_runs.py',11291,'2305b5271c2fd88131e65a7cc237a53eff562c5edde16e9ce5b78ddce2b2376c'),
 ('portable_lattice/l09/window-qualified-mask-ledger/window_ledger.py',11864,'c19d5945b611d2cff62079f2939cc20bdbd61bdd1615a166373740e7c53b32f5'),
 ('portable_lattice/l03/partial-point-residual/residual.py',10218,'1440f9731fde8850481fb576bdbe6a1cf43761ace6a340c992789356becd0bc1'),
)
MAX=2103296
ERROR=b'{"error":"INVALID_INPUT"}\n'
CLASSES=('forced','optional','duplicate','missing')
STATUS=('guaranteed_overload','possible_only_overload','no_overload_possible','unknown')
def check(v):
    if not v:raise ValueError('invalid known-only handoff')
def exact(v,ks):check(type(v) is dict and set(v)==set(ks))
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(v):check(type(v) is str and re.fullmatch('[0-9a-f]{64}',v) is not None);return v
def obj(values):
    d={}
    for k,v in values:check(k not in d);d[k]=v
    return d
def integer(s):check(s!='-0' and len(s)<=11);return int(s)
def bad(_):raise ValueError('integer metadata only')
def decode(b):return json.loads(b.decode('utf-8','strict'),object_pairs_hook=obj,parse_int=integer,parse_float=bad,parse_constant=bad)
def utc(s):
    check(type(s) is str);m=re.fullmatch(r'([0-9]{4})-([0-9]{2})-([0-9]{2})T([0-9]{2}):([0-9]{2}):([0-9]{2})Z',s);check(m is not None)
    return dt.datetime(*(int(x) for x in m.groups()),tzinfo=dt.timezone.utc)
def sec(d):return d.days*86400+d.seconds
def actual(part,wr,pp,wp):
    held=[]
    for rel,n,h in PINS:
        p=ROOT/rel;check(not p.is_symlink() and not p.parent.is_symlink())
        with p.open('rb') as f:b=f.read(n+1)
        check(len(b)==n and sha(b)==h);held.append((rel,b))
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        for rel,b in held:
            p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
        # Three literal reviewed entries: full partial C, known-only
        # window C and known-only verified A (not full range A).
        def call(i,q,digest,limit):
            raw=canon(q);check(len(raw)<=limit)
            x=subprocess.run([sys.executable,'-I','-B',str(root/PINS[i][0])],input=raw,capture_output=True,timeout=120,cwd=td,env={'PATH':'/usr/bin:/bin','LC_ALL':'C','TZ':'UTC'})
            check(x.returncode==0 and not x.stderr and len(x.stdout)<=1048576 and sha(x.stdout)==pin(digest))
            v=json.loads(x.stdout);check(canon(v)+b'\n'==x.stdout);return v
        q=part['known_reconciliation_request']
        return call(10,part,pp,1048576),call(9,wr,wp,1053696),call(3,q['range_request'],q['range_stdout_sha256'],262144)

def audit(q):
    exact(q,('partial_request','partial_stdout_sha256','window_ledger_request','window_stdout_sha256'));check(len(canon(q))<=MAX)
    part=q['partial_request'];wr=q['window_ledger_request'];pp=pin(q['partial_stdout_sha256']);wp=pin(q['window_stdout_sha256'])
    exact(part,('range_request','range_stdout_sha256','roster_points','known_reconciliation_request','known_reconciliation_stdout_sha256'))
    exact(wr,('qualified_request','qualified_stdout_sha256','windows'))
    known=part['known_reconciliation_request'];qr=wr['qualified_request']
    # No substitution or transformation of unknown range points: only
    # exact complete B known-only request and its exact pin may cross.
    check(canon(known)==canon(qr['reconciliation_request']) and part['known_reconciliation_stdout_sha256']==qr['reconciliation_stdout_sha256'])
    rr=part['range_request'];kr=known['range_request'];roster=part['roster_points']
    check(type(roster) is list and len(roster)<=64)
    ids=[r['id'] for r in rr['observations']];points={}
    for r in roster:
        exact(r,('id','timestamp'));i=r['id'];check(type(i) is str and i in ids and i not in points);points[i]=r['timestamp']
    check(len(ids)==len(set(ids))==len(points) and set(ids)==set(points))
    known_ids=[i for i in ids if points[i] is not None];known_set=set(known_ids)
    check(kr==dict(rr,observations=[r for r in rr['observations'] if r['id'] in known_set]) and known['supplied_points']==[dict(id=i,timestamp=points[i]) for i in known_ids])
    grid={k:rr[k] for k in ('start','end','step_seconds')};grid['observations']=[points[i] for i in known_ids]
    hr=qr['masked_runs_request']['alignment_request'];check(canon(hr['grid']['request'])==canon(grid) and hr['mask']=='unique_on_grid_only')
    a,w,ka=actual(part,wr,pp,wp)
    check(a['schema']=='pocket.lattice.l03.partial_point_residual.v1' and a['input_sha256']==sha(canon(part)) and a['known_reconciliation_stdout_sha256']==part['known_reconciliation_stdout_sha256'])
    check(w['schema']=='pocket.lattice.l09.window_qualified_mask_ledger.v1' and w['request_sha256']==sha(canon(wr)) and w['qualified_stdout_sha256']==wr['qualified_stdout_sha256'])
    check(ka['schema']=='pocket.lattice.l03.uncertain_grid.v1' and ka['input_sha256']==sha(canon(kr)) and ka['total_observations']==len(known_ids))
    check(all(w[k] is False for k in ('actual_load_measured','actual_capacity_measured','actual_timestamps_inferred','actual_overload_episode_inferred')))
    check(a['actual_timestamps_inferred'] is False and a['source_truth_verified'] is False and a['assignment_selected'] is False)
    begin=utc(grid['start']);n=sec(utc(grid['end'])-begin);step=grid['step_seconds'];check(type(step) is int and step>0 and 0<=n<2**31)
    nb=(n+step-1)//step;check(nb<=64 and nb==a['counts']['expected_buckets']==ka['expected_buckets'] and n==w['window_duration_seconds'])
    hit=collections.Counter();off=outside=0
    for t in grid['observations']:
        delta=sec(utc(t)-begin)
        if not 0<=delta<n:outside+=1
        elif delta%step:off+=1
        else:hit[delta//step]+=1
    check(len(hit)==a['counts']['known_distinct_on_grid'] and a['known_roster_count']==len(known_ids) and a['unknown_roster_count']==len(ids)-len(known_ids))
    check(a['known_classification']==dict(duplicate_on_grid_observations=sum(hit.values())-len(hit),off_grid_observations=off,out_of_window_observations=outside))
    status=[]
    for j,z in enumerate(ka['buckets']):
        check(z['index']==j and z['status'] in ('forced','optional','uncoverable'));status.append(z['status'])
    check(len(status)==nb and all(status[j]!='uncoverable' for j in hit))
    env=hr['envelope']['request'];check(env['window']==[0,n])
    cuts={0,n}|{j*step for j in range(nb)}
    for r in env['intervals']:
        lo,hi=max(0,r['start']),min(n,r['end'])
        if lo<hi:cuts.update((lo,hi))
    for r in env['schedule']:cuts.update((r['start'],r['end']))
    cuts=sorted(cuts);check(len(cuts)-1<=512);cells=[]
    for l,u in zip(cuts,cuts[1:]):
        j=l//step;check(0<=j<nb and l<u<=min(n,(j+1)*step))
        c=status[j] if hit[j]==1 else 'duplicate' if hit[j]>1 else 'missing'
        load=sum(r['weight'] for r in env['intervals'] if r['start']<=l<r['end'])
        spans=[r for r in env['schedule'] if r['start']<=l<r['end']];check(len(spans)<=1)
        s='unknown' if not spans else STATUS[0] if load>spans[0]['max_capacity'] else STATUS[1] if load>spans[0]['min_capacity'] else STATUS[2]
        cells.append((l,u,c,s,load))
    def span(a,b):return dict(start_offset_seconds=a,end_offset_seconds=b,duration_seconds=b-a)
    windows=[];rest=[];prev=0
    for r in wr['windows']:
        lo,hi=r['start'],r['end'];check(0<=prev<=lo<hi<=n)
        if prev<lo:rest.append((prev,lo))
        windows.append([(lo,hi)]);prev=hi
    if prev<n:rest.append((prev,n))
    check(len(windows)==len(w['windows']))
    # Independently reconcile every exact declared cell intersection with
    # each known-only reporting window and complement, including unknown
    # and non-mask durations; never use residual matching candidates.
    def band(spans,observed):
        check(observed['spans']==[span(l,u) for l,u in spans])
        cross={c:{s:[0,0] for s in STATUS} for c in CLASSES}
        for a,b in spans:
            for l,u,c,s,d in cells:
                z=max(0,min(b,u)-max(a,l));cross[c][s][0]+=z;cross[c][s][1]+=z*d
        check(observed['duration_seconds']==sum(u-l for l,u in spans)==sum(x[0] for y in cross.values() for x in y.values()))
        check(observed['cross_partition']=={c:{s:dict(duration_seconds=v[0],declared_demand_unit_time=str(v[1])) for s,v in row.items()} for c,row in cross.items()})
        for c in ('forced','optional'):
            r=observed['by_range_status'][c];check(r['known_duration_seconds']==sum(v[0] for s,v in cross[c].items() if s!='unknown') and r['unknown_duration_seconds']==cross[c]['unknown'][0])
    for spans,r in zip(windows+[rest],w['windows']+[w['complement']]):band(spans,r)
    check(sum(r['duration_seconds'] for r in w['windows']+[w['complement']])==n)
    return dict(schema='pocket.lattice.l03.partial_known_window_handoff.v1',input_sha256=sha(canon(q)),partial_stdout_sha256=pp,window_stdout_sha256=wp,
        known_reconciliation_stdout_sha256=part['known_reconciliation_stdout_sha256'],partial_point_feasibility=a,known_only_window_ledger=w,
        known_mask_is_partial_roster=bool(a['unknown_roster_count']),hypothetical_points_used_as_mask=False,conditional_point_ceiling_converted_to_duration=False,
        scope='Exact known-only explicit point projection for declared window ledger; separate conditional mathematical point ceiling is not a timestamp, observed duration, measured capacity or load.',
        actual_timestamps_inferred=False,actual_capacity_measured=False,actual_load_measured=False,source_truth_verified=False)
def main():
    try:
        check(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX+1);check(len(raw)<=MAX);out=canon(audit(decode(raw)))+b'\n';check(len(out)<=MAX)
    except (ValueError,TypeError,KeyError,IndexError,UnicodeError,OverflowError,RecursionError,OSError,subprocess.SubprocessError):sys.stderr.buffer.write(ERROR);return 2
    sys.stdout.buffer.write(out);return 0
if __name__=='__main__':raise SystemExit(main())
