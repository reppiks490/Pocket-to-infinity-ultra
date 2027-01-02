"""Exact supplied range-qualified mask runs fragmented into explicit reporting windows."""
import collections,datetime as dt,hashlib,json,os,re,subprocess,sys,tempfile
from pathlib import Path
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
)
Q=PINS[8][0];A=PINS[3][0];H=PINS[5][0];MAX_WIRE=1049600+4096;MAX_OUT=1048576
CLASSES=('forced','optional','duplicate','missing')
STATUS=('guaranteed_overload','possible_only_overload','no_overload_possible','unknown')
MODES=dict(guaranteed_runs={STATUS[0]},possible_envelope_runs={STATUS[0],STATUS[1]})
class PinError(ValueError):pass
def check(x):
 if not x:raise ValueError('INVALID_WINDOW_LEDGER')
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(pairs):
 d={}
 for k,v in pairs:check(k not in d);d[k]=v
 return d
def integer(s):check(s!='-0' and len(s)<=11);return int(s)
def no(_):raise ValueError('INVALID_WINDOW_LEDGER')
def pins():
 saved=[]
 for rel,n,h in PINS:
  p=ROOT/rel
  try:
   if p.is_symlink() or p.parent.is_symlink():raise PinError()
   with p.open('rb') as f:b=f.read(n+1)
  except OSError:raise PinError() from None
  if len(b)!=n or sha(b)!=h:raise PinError()
  saved.append((rel,b))
 return saved
def run(root,entry,q,pin,limit):
 check(entry in (Q,A,H) and type(pin) is str and re.fullmatch('[0-9a-f]{64}',pin) is not None and len(canon(q))<=limit)
 r=subprocess.run([sys.executable,'-I','-B',str(root/entry)],input=canon(q),capture_output=True,cwd=root,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=90)
 check(r.returncode==0 and not r.stderr and len(r.stdout)<=1048576+1 and sha(r.stdout)==pin)
 v=json.loads(r.stdout);return v
def actual(q,pin):
 saved=pins()
 with tempfile.TemporaryDirectory(prefix='l09-window-ledger-') as td:
  root=Path(td)
  for rel,b in saved:
   p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
  b=run(root,Q,q,pin,1049600)
  rr=q['reconciliation_request'];mr=q['masked_runs_request']
  a=run(root,A,rr['range_request'],rr['range_stdout_sha256'],262144)
  h=run(root,H,mr['alignment_request'],mr['h_stdout_sha256'],524288)
  return b,a,h
def utc(x):return dt.datetime.strptime(x,'%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=dt.timezone.utc)
def sec(x):return x.days*86400+x.seconds
def interval(a,b):return dict(start_offset_seconds=a,end_offset_seconds=b,duration_seconds=b-a)
def reconstruct(q,b,a,h):
 br=q['reconciliation_request'];mr=q['masked_runs_request'];rr=br['range_request'];hr=mr['alignment_request'];env=hr['envelope']['request']
 labels=hr['grid']['request'];begin=utc(labels['start']);n=sec(utc(labels['end'])-begin);step=labels['step_seconds'];nb=(n+step-1)//step
 check(0<=n<2**31 and nb<=64 and env['window']==[0,n] and nb==a['expected_buckets']==b['range_counts']['expected_buckets'])
 hits=collections.Counter()
 for t in labels['observations']:
  k=sec(utc(t)-begin)
  if 0<=k<n and k%step==0:hits[k//step]+=1
 statuses=[z['status'] for z in a['buckets']];check(len(statuses)==nb and all(z['index']==i for i,z in enumerate(a['buckets'])))
 cuts={0,n}|{i*step for i in range(nb)}
 for x in env['intervals']:
  lo,hi=max(0,x['start']),min(n,x['end'])
  if lo<hi:cuts.update((lo,hi))
 for x in env['schedule']:cuts.update((x['start'],x['end']))
 cells=[];full=[];cuts=sorted(cuts);check(len(cuts)-1<=512)
 for l,r in zip(cuts,cuts[1:]):
  i=l//step;check(0<=i<nb and l<r<=min(n,(i+1)*step))
  c=statuses[i] if hits[i]==1 else 'duplicate' if hits[i]>1 else 'missing'
  check(c in CLASSES)
  grid='unique_on_grid' if c in ('forced','optional') else c+'_on_grid'
  d=sum(x['weight'] for x in env['intervals'] if x['start']<=l<x['end'])
  spans=[x for x in env['schedule'] if x['start']<=l<x['end']];check(len(spans)<=1)
  cap=dict(min=spans[0]['min_capacity'],max=spans[0]['max_capacity']) if spans else None
  s='unknown' if cap is None else STATUS[0] if d>cap['max'] else STATUS[1] if d>cap['min'] else STATUS[2]
  cells.append((l,r,c,s,d));full.append(dict(start_offset_seconds=l,end_offset_seconds=r,bucket_ordinal=i,grid_class=grid,envelope_status=s,declared_load=d,capacity_bounds=cap))
 check(full==h['cells'])
 runs={};thresholds=mr['minimum_duration_seconds']
 for c in ('forced','optional'):
  known=sum(r-l for l,r,z,s,_ in cells if z==c and s!='unknown');unknown=sum(r-l for l,r,z,s,_ in cells if z==c and s=='unknown')
  up=b['by_range_status'][c];check(up['known_duration_seconds']==known and up['unknown_duration_seconds']==unknown)
  runs[c]={}
  for name,allowed in MODES.items():
   x=[]
   for l,r,z,s,_ in cells:
    if z!=c or s not in allowed:continue
    if x and x[-1]['end_offset_seconds']==l:x[-1]=interval(x[-1]['start_offset_seconds'],r)
    else:x.append(interval(l,r))
   d=sum(v['duration_seconds'] for v in x)
   expected=dict(runs=x,run_count=len(x),total_duration_seconds=d,longest_run_seconds=max([v['duration_seconds'] for v in x],default=0),
    duration_fraction=dict(numerator=d,denominator=known) if known else None,
    thresholds=[dict(minimum_duration_seconds=t,qualifying_run_count=sum(v['duration_seconds']>=t for v in x),qualifying_duration_seconds=sum(v['duration_seconds'] for v in x if v['duration_seconds']>=t)) for t in thresholds])
   check(expected==up[name]);runs[c][name]=x
 return n,cells,runs,thresholds
def partition(w,n):
 check(type(w) is list and len(w)<=8 and (w or n==0));windows=[];rest=[];prev=0
 for z in w:
  check(type(z) is dict and set(z)=={'start','end'});a,b=z['start'],z['end'];check(type(a) is int and type(b) is int and 0<=prev<=a<b<=n)
  if prev<a:rest.append((prev,a))
  windows.append((a,b));prev=b
 if prev<n:rest.append((prev,n))
 check(sum(b-a for a,b in windows+rest)==n)
 return windows,rest
def band(spans,cells,runs,thresholds):
 cross={c:{s:dict(duration_seconds=0,declared_demand_unit_time='0') for s in STATUS} for c in CLASSES};duration=sum(b-a for a,b in spans)
 for a,b in spans:
  for l,r,c,s,d in cells:
   z=max(0,min(b,r)-max(a,l))
   if z:
    v=cross[c][s];v['duration_seconds']+=z;v['declared_demand_unit_time']=str(int(v['declared_demand_unit_time'])+z*d)
 check(sum(v['duration_seconds'] for x in cross.values() for v in x.values())==duration)
 by={}
 for c in ('forced','optional'):
  known=sum(v['duration_seconds'] for s,v in cross[c].items() if s!='unknown');unknown=cross[c]['unknown']['duration_seconds']
  by[c]=dict(known_duration_seconds=known,unknown_duration_seconds=unknown)
  for name in MODES:
   fragments=[];touched=set();source=runs[c][name]
   for a,b in spans:
    for j,r in enumerate(source):
     l,u=max(a,r['start_offset_seconds']),min(b,r['end_offset_seconds'])
     if l<u:
      fragments.append(dict(**interval(l,u),whole_run_ordinal=j,whole_run_duration_seconds=r['duration_seconds']));touched.add(j)
   d=sum(x['duration_seconds'] for x in fragments);check(d<=known)
   by[c][name]=dict(fragments=fragments,fragment_count=len(fragments),total_fragment_seconds=d,distinct_whole_runs_touching=len(touched),duration_fraction=dict(numerator=d,denominator=known) if known else None,
      thresholds=[dict(minimum_duration_seconds=t,qualifying_fragment_count=sum(v['duration_seconds']>=t for v in fragments),qualifying_fragment_seconds=sum(v['duration_seconds'] for v in fragments if v['duration_seconds']>=t),qualifying_whole_runs_touching=sum(source[j]['duration_seconds']>=t for j in touched)) for t in thresholds])
 return dict(spans=[interval(a,b) for a,b in spans],duration_seconds=duration,cross_partition=cross,by_range_status=by)
def audit(req):
 check(type(req) is dict and set(req)=={'qualified_request','qualified_stdout_sha256','windows'} and len(canon(req))<=MAX_WIRE)
 q=req['qualified_request'];b,a,h=actual(q,req['qualified_stdout_sha256'])
 check(b['schema']=='pocket.lattice.l09.range_qualified_mask_runs.v1' and b['input_sha256']==sha(canon(q)) and a['schema']=='pocket.lattice.l03.uncertain_grid.v1' and h['schema']=='pocket.lattice.l09.grid_envelope_alignment.v1')
 n,cells,runs,thresholds=reconstruct(q,b,a,h);windows,rest=partition(req['windows'],n)
 win=[band([v],cells,runs,thresholds) for v in windows];comp=band(rest,cells,runs,thresholds);allbands=win+[comp];whole=band([(0,n)] if n else [],cells,runs,thresholds)
 for c in CLASSES:
  for s in STATUS:
   check(sum(x['cross_partition'][c][s]['duration_seconds'] for x in allbands)==whole['cross_partition'][c][s]['duration_seconds'] and sum(int(x['cross_partition'][c][s]['declared_demand_unit_time']) for x in allbands)==int(whole['cross_partition'][c][s]['declared_demand_unit_time']))
 check(sum(x['duration_seconds'] for x in allbands)==n)
 proof={}
 for c in ('forced','optional'):
  proof[c]={}
  for name in MODES:
   source=runs[c][name];pieces=collections.defaultdict(list)
   for bandout in allbands:
    for v in bandout['by_range_status'][c][name]['fragments']:pieces[v['whole_run_ordinal']].append((v['start_offset_seconds'],v['end_offset_seconds']))
   for j,r in enumerate(source):
    p=sorted(pieces[j]);check(p and p[0][0]==r['start_offset_seconds'] and p[-1][1]==r['end_offset_seconds'] and all(x[1]==y[0] for x,y in zip(p,p[1:])))
   check(len(pieces)==len(source))
   proof[c][name]=dict(original_run_count=len(source),cross_partition_run_count=sum(len(v)>1 for v in pieces.values()),original_qualifying_counts=b['by_range_status'][c][name]['thresholds'])
 return dict(schema='pocket.lattice.l09.window_qualified_mask_ledger.v1',request_sha256=sha(canon(req)),qualified_stdout_sha256=req['qualified_stdout_sha256'],window_duration_seconds=n,windows=win,complement=comp,whole_run_partition=proof,
   scope='Exact disjoint reporting windows and complement over caller declared unique-mask range classes and envelope runs. Physical duration is coordinate arithmetic, not measured observation; fragments and whole-run touching counts differ, no actual overload, allocation, dispatch or scenario attainability.',actual_load_measured=False,actual_capacity_measured=False,actual_timestamps_inferred=False,actual_overload_episode_inferred=False)
def main():
 try:
  check(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_WIRE+1);check(len(raw)<=MAX_WIRE)
  q=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=unique,parse_int=integer,parse_float=no,parse_constant=no);out=canon(audit(q))+b'\n';check(len(out)<=MAX_OUT);sys.stdout.buffer.write(out);return 0
 except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
 except (ValueError,TypeError,KeyError,IndexError,OverflowError,RecursionError,OSError,subprocess.TimeoutExpired):print('{"error":"INVALID_WINDOW_LEDGER"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
