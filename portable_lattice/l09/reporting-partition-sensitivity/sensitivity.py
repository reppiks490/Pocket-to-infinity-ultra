"""Fixed same-Q reporting partition sensitivity; no inferred episode/identity."""
import hashlib,json,os,re,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS=(
 ('portable_lattice/l03/grid_coverage.py', 5739, 'eaabd97615949c59808ada2d2c5e8a46a05a9d7432e96376df65b6c9d4696868'),
 ('portable_lattice/l03/range-point-reconciliation/reconcile.py', 9532, 'd1fe81d98b2c4f14b821a6f9dff42282c036d2e4688bba960ab2a228db820a5a'),
 ('portable_lattice/l03/uncertain-grid/uncertain_grid.py', 5617, 'a7e58dac28f4e411748331f876db8c039bb73307838145ab890f5ae6e68f3f22'),
 ('portable_lattice/l03/verified-grid-entry/verified_entry.py', 2840, '7d95b7733f0fff2569232aa0830ee1cb252928dec30ca9525f479716c8820be8'),
 ('portable_lattice/l09/capacity-envelope/envelope.py', 9560, '787855d000eb5aae2b61aef1f2a330a9ea8aa6397724c2bb4cf3898d1d9eeb89'),
 ('portable_lattice/l09/grid-envelope-alignment/grid_envelope_alignment.py', 12731, '9e387e51dad3521b2e50b38f471807972b8550658b9e098c8ed9d483bbc5b512'),
 ('portable_lattice/l09/interval_ledger.py', 6380, '8df39a633a64d242854058cd0f004b2c0f708e3bd6f6c40b4a55ea3da1b98309'),
 ('portable_lattice/l09/masked-envelope-runs/masked_runs.py', 8824, '4fc4d3a2cd171db00f6fc07baa8049bb891ea03eb1341b092004e98a5cec3366'),
 ('portable_lattice/l09/range-qualified-mask-runs/qualified_runs.py', 11291, '2305b5271c2fd88131e65a7cc237a53eff562c5edde16e9ce5b78ddce2b2376c'),
 ('portable_lattice/l09/window-qualified-mask-ledger/window_ledger.py', 11864, 'c19d5945b611d2cff62079f2939cc20bdbd61bdd1615a166373740e7c53b32f5'),
)
C=PINS[9][0];Q=PINS[8][0];MAX_IN=2107392;MAX_OUT=4*1024*1024;MAX_ROWS=4096
CLASSES=('forced','optional');MODES=('guaranteed_runs','possible_envelope_runs')
SCOPES=('all','windows','complement')
class PinError(ValueError):pass
def check(x):
 if not x:raise ValueError('INVALID_PARTITION_SENSITIVITY')
def keys(x,k):check(type(x) is dict and set(x)==set(k))
def cj(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(v):return hashlib.sha256(v).hexdigest()
def pin(v):check(type(v) is str and re.fullmatch('[0-9a-f]{64}',v) is not None);return v
def unique(pairs):
 d={}
 for k,v in pairs:check(k not in d);d[k]=v
 return d
def integer(s):check(s!='-0' and len(s)<=11);return int(s)
def no(_):raise ValueError('invalid numeric metadata')
def preflight():
 out=[]
 for rel,n,h in PINS:
  p=ROOT/rel
  try:
   if any(x.is_symlink() for x in (p,*p.parents) if ROOT in (x,*x.parents)):raise PinError()
   with p.open('rb') as f:b=f.read(n+1)
  except OSError:raise PinError() from None
  if len(b)!=n or sha(b)!=h:raise PinError()
  out.append((rel,b))
 return out
def run(root,entry,req,p,limit):
 check(entry in (C,Q) and len(cj(req))<=limit)
 r=subprocess.run([sys.executable,'-I','-B',str(root/entry)],input=cj(req),capture_output=True,cwd=root,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=120)
 check(r.returncode==0 and not r.stderr and len(r.stdout)<=1048576 and sha(r.stdout)==pin(p));v=json.loads(r.stdout);check(cj(v)+b'\n'==r.stdout);return v
def interval(a,b):return dict(start_offset_seconds=a,end_offset_seconds=b,duration_seconds=b-a)
def partition(w,n):
 check(type(n) is int and 0<=n<2**31 and type(w) is list and len(w)<=8 and (w or n==0))
 parts=[];rest=[];prev=0
 for z in w:
  keys(z,('start','end'));a,b=z['start'],z['end'];check(type(a) is int and type(b) is int and prev<=a<b<=n)
  if prev<a:rest.append((prev,a))
  parts.append([(a,b)]);prev=b
 if prev<n:rest.append((prev,n))
 check(sum(b-a for part in parts+[rest] for a,b in part)==n)
 return parts+[rest]
def overlap(a,b,u,v):return max(0,min(b,v)-max(a,u))
def scope_record(parts,env):
 duration=sum(b-a for a,b in parts);known=sum(overlap(a,b,x['start'],x['end']) for a,b in parts for x in env['schedule'])
 check(0<=known<=duration)
 return dict(spans=[interval(a,b) for a,b in parts],duration_seconds=duration,known_seconds=known,unknown_seconds=duration-known)
def analyze_side(req,c,n,env,originals,thresholds):
 spans=partition(req['windows'],n);bands=c['windows']+[c['complement']];check(len(spans)==len(bands))
 for part,band in zip(spans,bands):
  sc=scope_record(part,env);check(band['spans']==sc['spans'] and band['duration_seconds']==sc['duration_seconds'])
  cross=band['cross_partition'];unknown=sum(x['unknown']['duration_seconds'] for x in cross.values());check(unknown==sc['unknown_seconds'])
  for cl in CLASSES:
   km=sum(v['duration_seconds'] for s,v in cross[cl].items() if s!='unknown');um=cross[cl]['unknown']['duration_seconds'];info=band['by_range_status'][cl];check(km==info['known_duration_seconds'] and um==info['unknown_duration_seconds'])
 stores={}
 for cl in CLASSES:
  for mode in MODES:
   ends=originals[cl,mode];pieces=[{s:[] for s in SCOPES} for _ in ends]
   for j,(part,band) in enumerate(zip(spans,bands)):
    f=[];touched=set();kind='complement' if j==len(spans)-1 else 'windows'
    for x,y in part:
     for k,(a,b) in enumerate(ends):
      l,u=max(x,a),min(y,b)
      if l<u:
       f.append(dict(**interval(l,u),whole_run_ordinal=k,whole_run_duration_seconds=b-a));touched.add(k);pieces[k]['all'].append((l,u));pieces[k][kind].append((l,u))
    info=band['by_range_status'][cl];actual=info[mode];d=sum(z['duration_seconds'] for z in f);known=info['known_duration_seconds'];check(d<=known)
    ts=[dict(minimum_duration_seconds=t,qualifying_fragment_count=sum(z['duration_seconds']>=t for z in f),qualifying_fragment_seconds=sum(z['duration_seconds'] for z in f if z['duration_seconds']>=t),qualifying_whole_runs_touching=sum(ends[k][1]-ends[k][0]>=t for k in touched)) for t in thresholds]
    check(actual==dict(fragments=f,fragment_count=len(f),total_fragment_seconds=d,distinct_whole_runs_touching=len(touched),duration_fraction=dict(numerator=d,denominator=known) if known else None,thresholds=ts))
   for k,(a,b) in enumerate(ends):
    z=sorted(pieces[k]['all']);check(z and z[0][0]==a and z[-1][1]==b and all(l[1]==r[0] for l,r in zip(z,z[1:])) and sum(y-x for x,y in z)==b-a)
   cp=sum(len(z['all'])>1 for z in pieces);whole=[dict(minimum_duration_seconds=t,qualifying_run_count=sum(b-a>=t for a,b in ends),qualifying_duration_seconds=sum(b-a for a,b in ends if b-a>=t)) for t in thresholds]
   check(c['whole_run_partition'][cl][mode]==dict(original_run_count=len(ends),cross_partition_run_count=cp,original_qualifying_counts=whole))
   stores[cl,mode]=pieces
 summary=dict(windows=[scope_record(z,env) for z in spans[:-1]],complement=scope_record(spans[-1],env))
 return stores,summary
def metrics(parts,t):
 lengths=[b-a for a,b in parts]
 return dict(fragment_count=len(lengths),fragment_seconds=sum(lengths),qualifying_fragment_count=sum(x>=t for x in lengths),qualifying_fragment_seconds=sum(x for x in lengths if x>=t),whole_run_touched=bool(lengths),has_qualifying_fragment=any(x>=t for x in lengths))
NUMBERS=('fragment_count','fragment_seconds','qualifying_fragment_count','qualifying_fragment_seconds')
def summarize(rows):
 return {**{k:sum(r[k] for r in rows) for k in NUMBERS},'distinct_whole_runs_touching':sum(r['whole_run_touched'] for r in rows),'original_runs_with_qualifying_fragment':sum(r['has_qualifying_fragment'] for r in rows)}
def turn(rows):
 v=dict(neither=0,before_only=0,after_only=0,both=0)
 for a,b in rows:v['both' if a and b else 'before_only' if a else 'after_only' if b else 'neither']+=1
 return v
def audit(data):
 keys(data,('before_ledger_request','before_stdout_sha256','after_ledger_request','after_stdout_sha256'))
 b=data['before_ledger_request'];a=data['after_ledger_request'];bp=pin(data['before_stdout_sha256']);ap=pin(data['after_stdout_sha256'])
 for x in (b,a):keys(x,('qualified_request','qualified_stdout_sha256','windows'))
 q=b['qualified_request'];qp=pin(b['qualified_stdout_sha256']);check(cj(q)==cj(a['qualified_request']) and qp==pin(a['qualified_stdout_sha256']))
 saved=preflight()
 with tempfile.TemporaryDirectory(prefix='l09-partition-sensitivity-') as td:
  root=Path(td)
  for rel,raw in saved:
   f=root/rel;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(raw)
  bc=run(root,C,b,bp,1053696);ac=run(root,C,a,ap,1053696);qr=run(root,Q,q,qp,1049600)
 for r,req in ((bc,b),(ac,a)):
  check(r['schema']=='pocket.lattice.l09.window_qualified_mask_ledger.v1' and r['request_sha256']==sha(cj(req)) and r['qualified_stdout_sha256']==qp and all(r[k] is False for k in ('actual_capacity_measured','actual_load_measured','actual_timestamps_inferred','actual_overload_episode_inferred')))
 check(qr['schema']=='pocket.lattice.l09.range_qualified_mask_runs.v1' and qr['input_sha256']==sha(cj(q)))
 env=q['masked_runs_request']['alignment_request']['envelope']['request'];n=bc['window_duration_seconds'];check(ac['window_duration_seconds']==n and env['window']==[0,n])
 thresholds=q['masked_runs_request']['minimum_duration_seconds'];check(type(thresholds) is list and 1<=len(thresholds)<=8 and len(set(thresholds))==len(thresholds) and all(type(t) is int and 1<=t<2**31 for t in thresholds))
 originals={}
 for cl in CLASSES:
  for mode in MODES:
   v=qr['by_range_status'][cl][mode];ends=[];prev=-1
   check(len(v['runs'])<=512)
   for r in v['runs']:
    l,u=r['start_offset_seconds'],r['end_offset_seconds'];check(type(l) is int and type(u) is int and 0<=l<u<=n and l>prev and r==interval(l,u));ends.append((l,u));prev=u
   check(v['run_count']==len(ends) and v['total_duration_seconds']==sum(u-l for l,u in ends))
   check(v['thresholds']==[dict(minimum_duration_seconds=t,qualifying_run_count=sum(u-l>=t for l,u in ends),qualifying_duration_seconds=sum(u-l for l,u in ends if u-l>=t)) for t in thresholds])
   originals[cl,mode]=ends
 check(sum(len(x) for x in originals.values())*len(thresholds)<=MAX_ROWS)
 bs,bsummary=analyze_side(b,bc,n,env,originals,thresholds);ass,asummary=analyze_side(a,ac,n,env,originals,thresholds);groups=[]
 for cl in CLASSES:
  for mode in MODES:
   ends=originals[cl,mode]
   for t in thresholds:
    rows=[]
    for k,(l,u) in enumerate(ends):
     before={s:metrics(bs[cl,mode][k][s],t) for s in SCOPES};after={s:metrics(ass[cl,mode][k][s],t) for s in SCOPES}
     check(before['all']['fragment_seconds']==after['all']['fragment_seconds']==u-l)
     rows.append(dict(whole_run_ordinal=k,whole_start=l,whole_end=u,whole_duration_seconds=u-l,original_qualifies=u-l>=t,before=before,after=after,delta={s:{x:after[s][x]-before[s][x] for x in NUMBERS} for s in SCOPES}))
    before={s:summarize([r['before'][s] for r in rows]) for s in SCOPES};after={s:summarize([r['after'][s] for r in rows]) for s in SCOPES}
    transition={s:turn([(r['before'][s]['has_qualifying_fragment'],r['after'][s]['has_qualifying_fragment']) for r in rows]) for s in SCOPES}
    groups.append(dict(mask_class=cl,run_mode=mode,threshold_seconds=t,original_run_count=len(ends),original_qualifying_count=sum(u-l>=t for l,u in ends),original_qualifying_seconds=sum(u-l for l,u in ends if u-l>=t),before=before,after=after,delta={s:{k:after[s][k]-before[s][k] for k in before[s]} for s in SCOPES},all_fragment_transition=transition['all'],window_fragment_transition=transition['windows'],complement_fragment_transition=transition['complement'],runs=rows))
 return dict(schema='pocket.lattice.l09.reporting_partition_sensitivity.v1',qualified_request_sha256=sha(cj(q)),qualified_stdout_sha256=qp,before_stdout_sha256=bp,after_stdout_sha256=ap,before_request_sha256=sha(cj(b)),after_request_sha256=sha(cj(a)),window_duration_seconds=n,before=bsummary,after=asummary,groups=groups,original_qualification_invariant=True,whole_run_touch_counts_additive=False,actual_timestamps_inferred=False,actual_overload_episode_inferred=False,actual_load_measured=False,actual_capacity_measured=False,scope='Same exact mathematical Q run ordinal universe. Different explicit reporting partitions only; no actual identity, episode, capacity/load inference, allocation or operation.')
def main():
 try:
  check(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_IN+1);check(len(raw)<=MAX_IN);x=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=unique,parse_int=integer,parse_float=no,parse_constant=no)
  out=cj(audit(x))+b'\n';check(len(out)<=MAX_OUT);sys.stdout.buffer.write(out);return 0
 except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
 except (ValueError,TypeError,KeyError,IndexError,AttributeError,OverflowError,OSError,RecursionError,UnicodeError,subprocess.SubprocessError):print('{"error":"INVALID_PARTITION_SENSITIVITY"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
