"""Fixed actual C/Q run-fragment → three inert typed tables."""
import collections,hashlib,json,os,re,subprocess,sys,tempfile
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
 ('portable_lattice/l14/inert_table.py', 6389, 'fcd500019cc63038ee7e2fde271a13311c788003423bee36e03b8b823dc91c2a'),
)
C=PINS[9][0];Q=PINS[8][0];T=PINS[10][0]
MAX_IN=1057792;MAX_OUT=4*1024*1024;MAX_ROWS=1000
CLASSES=('forced','optional');MODES=('guaranteed_runs','possible_envelope_runs')
HEAD_F=['band_kind','band_ordinal','span_ordinal','mask_class','run_mode','whole_run_ordinal','whole_start','whole_end','whole_duration_seconds','fragment_start','fragment_end','fragment_duration_seconds']
HEAD_B=['band_kind','band_ordinal','band_spans','mask_class','run_mode','threshold_seconds','known_seconds','unknown_seconds','fragment_count','total_fragment_seconds','distinct_whole_runs_touching','fraction_numerator','fraction_denominator','qualifying_fragment_count','qualifying_fragment_seconds','qualifying_whole_runs_touching']
HEAD_G=['mask_class','run_mode','threshold_seconds','original_run_count','cross_partition_run_count','original_run_seconds','qualifying_original_run_count','qualifying_original_seconds']
class PinError(ValueError):pass
def check(ok):
 if not ok:raise ValueError('INVALID_RUN_TRANSPORT')
def keys(v,ks):check(type(v) is dict and set(v)==set(ks))
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(v):return hashlib.sha256(v).hexdigest()
def unique(pairs):
 d={}
 for k,v in pairs:check(k not in d);d[k]=v
 return d
def integer(s):check(s!='-0' and len(s)<=11);return int(s)
def no(_):raise ValueError('invalid numeric metadata')
def pin(x):check(type(x) is str and re.fullmatch('[0-9a-f]{64}',x) is not None);return x
def preflight():
 saved=[]
 for rel,n,h in PINS:
  p=ROOT/rel
  try:
   if any(z.is_symlink() for z in (p,*p.parents) if ROOT in (z,*z.parents)):raise PinError()
   with p.open('rb') as f:b=f.read(n+1)
  except OSError:raise PinError() from None
  if len(b)!=n or sha(b)!=h:raise PinError()
  saved.append((rel,b))
 return saved
def run(root,entry,q,limit,maximum):
 check(entry in (C,Q,T));b=canon(q);check(len(b)<=limit)
 r=subprocess.run([sys.executable,'-I','-B',str(root/entry)],input=b,capture_output=True,cwd=root,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=120)
 check(r.returncode==0 and not r.stderr and len(r.stdout)<=maximum)
 v=json.loads(r.stdout);check(canon(v)+b'\n'==r.stdout)
 return v,sha(r.stdout)
def interval(a,b):return dict(start_offset_seconds=a,end_offset_seconds=b,duration_seconds=b-a)
def spans(req,n):
 check(type(n) is int and 0<=n<2**31 and type(req) is list and len(req)<=8 and (req or n==0))
 parts=[];rest=[];prev=0
 for r in req:
  keys(r,('start','end'));a,b=r['start'],r['end'];check(type(a) is int and type(b) is int and prev<=a<b<=n)
  if prev<a:rest.append((prev,a))
  parts.append([(a,b)]);prev=b
 if prev<n:rest.append((prev,n))
 check(sum(b-a for group in parts+[rest] for a,b in group)==n)
 return parts+[rest]
def tables(req,c,q):
 n=c['window_duration_seconds'];parts=spans(req['windows'],n);bands=c['windows']+[c['complement']];check(len(parts)==len(bands))
 thresholds=req['qualified_request']['masked_runs_request']['minimum_duration_seconds'];check(type(thresholds) is list and 1<=len(thresholds)<=8 and len(set(thresholds))==len(thresholds) and all(type(t) is int and 1<=t<2**31 for t in thresholds))
 fr=[];br=[];gr=[]
 for cl in CLASSES:
  for mode in MODES:
   original=q['by_range_status'][cl][mode];runs=original['runs'];check(type(runs) is list and len(runs)<=512)
   ends=[];prev=-1
   for r in runs:
    a,b=r['start_offset_seconds'],r['end_offset_seconds'];check(type(a) is int and type(b) is int and 0<=a<b<=n and a>prev and r==interval(a,b));prev=b;ends.append((a,b))
   pieces=collections.defaultdict(list)
   check(original['run_count']==len(ends) and original['total_duration_seconds']==sum(b-a for a,b in ends))
   for i,(part,band) in enumerate(zip(parts,bands)):
    kind,ord=('complement',-1) if i==len(parts)-1 else ('window',i)
    check(band['spans']==[interval(a,b) for a,b in part] and band['duration_seconds']==sum(b-a for a,b in part))
    info=band['by_range_status'][cl];actual=info[mode];cross=band['cross_partition'][cl]
    known=sum(x['duration_seconds'] for status,x in cross.items() if status!='unknown');unknown=cross['unknown']['duration_seconds']
    check(known==info['known_duration_seconds'] and unknown==info['unknown_duration_seconds'])
    f=[];touched=set()
    for j,(u,v) in enumerate(part):
     for k,(a,b) in enumerate(ends):
      l,h=max(a,u),min(b,v)
      if l<h:
       f.append(dict(**interval(l,h),whole_run_ordinal=k,whole_run_duration_seconds=b-a));touched.add(k);pieces[k].append((l,h))
       fr.append([kind,ord,j,cl,mode,k,a,b,b-a,l,h,h-l])
    d=sum(z['duration_seconds'] for z in f);check(d<=known)
    fraction=dict(numerator=d,denominator=known) if known else None
    stats=[]
    for t in thresholds:
     fc=sum(z['duration_seconds']>=t for z in f);fs=sum(z['duration_seconds'] for z in f if z['duration_seconds']>=t);wt=sum(ends[k][1]-ends[k][0]>=t for k in touched)
     stats.append(dict(minimum_duration_seconds=t,qualifying_fragment_count=fc,qualifying_fragment_seconds=fs,qualifying_whole_runs_touching=wt))
     br.append([kind,ord,canon(part).decode('ascii'),cl,mode,t,known,unknown,len(f),d,len(touched),d if known else None,known if known else None,fc,fs,wt])
    check(actual==dict(fragments=f,fragment_count=len(f),total_fragment_seconds=d,distinct_whole_runs_touching=len(touched),duration_fraction=fraction,thresholds=stats))
   check(set(pieces)==set(range(len(ends))))
   for k,(a,b) in enumerate(ends):
    z=sorted(pieces[k]);check(z[0][0]==a and z[-1][1]==b and all(l[1]==r[0] for l,r in zip(z,z[1:])) and sum(y-x for x,y in z)==b-a)
   cp=sum(len(v)>1 for v in pieces.values());whole=[]
   for t in thresholds:
    count=sum(b-a>=t for a,b in ends);duration=sum(b-a for a,b in ends if b-a>=t)
    whole.append(dict(minimum_duration_seconds=t,qualifying_run_count=count,qualifying_duration_seconds=duration))
    gr.append([cl,mode,t,len(ends),cp,sum(b-a for a,b in ends),count,duration])
   check(original['thresholds']==whole and c['whole_run_partition'][cl][mode]==dict(original_run_count=len(ends),cross_partition_run_count=cp,original_qualifying_counts=whole))
 # Deterministic band-major rows for consumers; global rows remain class/mode/threshold order.
 fr.sort(key=lambda x:(x[0]=='complement',x[1],CLASSES.index(x[3]),MODES.index(x[4]),x[2],x[5]))
 br.sort(key=lambda x:(x[0]=='complement',x[1],CLASSES.index(x[3]),MODES.index(x[4]),thresholds.index(x[5])))
 return {'fragments':dict(headers=HEAD_F,rows=fr),'band_thresholds':dict(headers=HEAD_B,rows=br),'global_thresholds':dict(headers=HEAD_G,rows=gr)}
def audit(request):
 keys(request,('ledger_request','ledger_stdout_sha256'));req=request['ledger_request'];p=pin(request['ledger_stdout_sha256']);check(len(canon(req))<=1053696)
 saved=preflight()
 with tempfile.TemporaryDirectory(prefix='l09-run-transport-') as td:
  root=Path(td)
  for rel,b in saved:
   z=root/rel;z.parent.mkdir(parents=True,exist_ok=True);z.write_bytes(b)
  c,ch=run(root,C,req,1053696,1048576);check(ch==p and c['schema']=='pocket.lattice.l09.window_qualified_mask_ledger.v1' and c['request_sha256']==sha(canon(req)) and c['qualified_stdout_sha256']==req['qualified_stdout_sha256'])
  q,qh=run(root,Q,req['qualified_request'],1049600,1048576);check(qh==pin(req['qualified_stdout_sha256']) and q['schema']=='pocket.lattice.l09.range_qualified_mask_runs.v1' and q['input_sha256']==sha(canon(req['qualified_request'])))
  check(all(c[k] is False for k in ('actual_capacity_measured','actual_load_measured','actual_timestamps_inferred','actual_overload_episode_inferred')))
  ts=tables(req,c,q);check(all(len(t['rows'])<=MAX_ROWS and len(canon(t))<=2*1024*1024 for t in ts.values()))
  out={}
  for name in ('fragments','band_thresholds','global_thresholds'):
   t=ts[name];e,eh=run(root,T,dict(operation='encode',table=t),5*1024*1024,4*1024*1024)
   keys(e,('transport','manifest'));m=e['manifest'];check(m['schema']=='l14-inert-table-v1' and m['table_sha256']==sha(canon(t)) and m['transport_sha256']==sha(e['transport'].encode('ascii')) and m['rows']==len(t['rows']) and m['columns']==len(t['headers']))
   d,dh=run(root,T,dict(operation='decode',**e),5*1024*1024,2*1024*1024);check(canon(d)==canon(t));out[name]=dict(inert_table=e,encode_stdout_sha256=eh,decode_stdout_sha256=dh)
 return dict(schema='pocket.lattice.l09.run_fragment_transport.v1',ledger_request_sha256=sha(canon(req)),ledger_stdout_sha256=ch,qualified_stdout_sha256=qh,window_duration_seconds=c['window_duration_seconds'],tables=out,scope='Exact mathematical clipped runs on supplied declared coordinates. Whole-run touches nonadditive across bands; modes separate. No measured overload, actual observation, dispatch or allocation.',whole_run_touch_counts_additive=False,actual_overload_episode_inferred=False,actual_load_measured=False,actual_capacity_measured=False,actual_timestamps_inferred=False)
def main():
 try:
  check(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_IN+1);check(len(raw)<=MAX_IN);q=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=unique,parse_int=integer,parse_float=no,parse_constant=no)
  out=canon(audit(q))+b'\n';check(len(out)<=MAX_OUT);sys.stdout.buffer.write(out);return 0
 except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
 except (ValueError,TypeError,KeyError,IndexError,AttributeError,OverflowError,OSError,RecursionError,UnicodeError,subprocess.SubprocessError):print('{"error":"INVALID_RUN_TRANSPORT"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
