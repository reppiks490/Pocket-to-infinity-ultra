"""Fixed L09-C reporting ledger to exact L14 inert-table handoff."""
import collections,datetime as dt,hashlib,json,os,re,subprocess,sys,tempfile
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
C=PINS[9][0];T=PINS[10][0];MAX_IN=1057792;MAX_C=1053696;MAX_OUT=524288
CLASSES=('forced','optional','duplicate','missing')
STATUS=('guaranteed_overload','possible_only_overload','no_overload_possible','unknown')
HEAD=['band_kind','band_ordinal','band_half_open_spans','band_duration_seconds','mask_class','envelope_status','duration_seconds','declared_demand_unit_time','declared_demand_unit','duration_unit']
class PinError(ValueError):pass
def check(ok):
 if not ok:raise ValueError('INVALID_LEDGER_TRANSPORT')
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(pairs):
 d={}
 for k,v in pairs:check(k not in d);d[k]=v
 return d
def integer(s):check(s!='-0' and len(s)<=11);return int(s)
def no(_):raise ValueError('INVALID_LEDGER_TRANSPORT')
def keys(x,k):check(type(x) is dict and set(x)==set(k))
def preflight():
 buffers=[]
 for rel,n,h in PINS:
  p=ROOT/rel
  try:
   if any(z.is_symlink() for z in (p,*p.parents) if z!=ROOT.parent and ROOT in (z,*z.parents)):raise PinError()
   with p.open('rb') as f:b=f.read(n+1)
  except OSError:raise PinError() from None
  if len(b)!=n or sha(b)!=h:raise PinError()
  buffers.append((rel,b))
 return buffers
def run(root,entry,q,limit,maximum):
 check(entry in (C,T))
 b=canon(q);check(len(b)<=limit)
 r=subprocess.run([sys.executable,'-I','-B',str(root/entry)],input=b,capture_output=True,cwd=root,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=120)
 check(r.returncode==0 and not r.stderr and len(r.stdout)<=maximum)
 v=json.loads(r.stdout);check(canon(v)+b'\n'==r.stdout)
 return v,sha(r.stdout)
def partition(w,n):
 check(type(w) is list and len(w)<=8 and type(n) is int and 0<=n<2**31)
 spans=[];rest=[];prev=0
 for v in w:
  keys(v,('start','end'));a,b=v['start'],v['end'];check(type(a) is int and type(b) is int and prev<=a<b<=n)
  if prev<a:rest.append((prev,a))
  spans.append([(a,b)]);prev=b
 if prev<n:rest.append((prev,n))
 return spans+[rest]
def utc(s):return dt.datetime.strptime(s,'%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=dt.timezone.utc)
def secs(x):return x.days*86400+x.seconds
def decimal(s):
 check(type(s) is str and re.fullmatch(r'0|[1-9][0-9]{0,31}',s) is not None);return int(s)
def assemble(req,c):
 q=req['qualified_request'];hr=q['masked_runs_request']['alignment_request'];grid=hr['grid']['request'];envelope=hr['envelope'];env=envelope['request'];unit=envelope['units']['demand'];check(envelope['units']['duration']=='seconds')
 n=env['window'][1];check(env['window']==[0,n] and c['window_duration_seconds']==n and c['schema']=='pocket.lattice.l09.window_qualified_mask_ledger.v1' and c['request_sha256']==sha(canon(req)) and c['qualified_stdout_sha256']==req['qualified_stdout_sha256'])
 parts=partition(req['windows'],n);bands=c['windows']+[c['complement']];check(len(parts)==len(bands))
 start=utc(grid['start']);step=grid['step_seconds'];check(secs(utc(grid['end'])-start)==n and type(step) is int and step>0)
 size=(n+step-1)//step;check(size<=64)
 counts=collections.Counter(secs(utc(x)-start) for x in grid['observations'])
 cuts={0,n}|{j*step for j in range(size)}
 for x in env['intervals']:
  a,b=max(0,x['start']),min(n,x['end'])
  if a<b:cuts.update((a,b))
 for x in env['schedule']:cuts.update((x['start'],x['end']))
 for spans in parts:
  for a,b in spans:cuts.update((a,b))
 cuts=sorted(cuts);check(len(cuts)<=530)
 expected=[];rows=[];mass=duration=0
 for k,(spans,band) in enumerate(zip(parts,bands)):
  geom=[dict(start_offset_seconds=a,end_offset_seconds=b,duration_seconds=b-a) for a,b in spans]
  d=sum(b-a for a,b in spans);check(band['spans']==geom and band['duration_seconds']==d)
  # Independently reconstruct each non-range-labelled elementary physical cell.
  oracle=collections.defaultdict(lambda:[0,0])
  for a,b in zip(cuts,cuts[1:]):
   if not any(x<=a and b<=y for x,y in spans):continue
   hits=counts[(a//step)*step];cl='unique' if hits==1 else 'missing' if hits==0 else 'duplicate'
   load=sum(x['weight'] for x in env['intervals'] if x['start']<=a<x['end'])
   caps=[x for x in env['schedule'] if x['start']<=a<x['end']];check(len(caps)<=1)
   st=STATUS[3] if not caps else STATUS[0] if load>caps[0]['max_capacity'] else STATUS[1] if load>caps[0]['min_capacity'] else STATUS[2]
   e=oracle[cl,st];e[0]+=b-a;e[1]+=(b-a)*load
  xband=band['cross_partition'];keys(xband,CLASSES)
  seen=collections.defaultdict(lambda:[0,0]);sd=sm=0
  kind,ordinal=('complement',-1) if k==len(parts)-1 else ('window',k)
  for cl in CLASSES:
   keys(xband[cl],STATUS)
   for st in STATUS:
    x=xband[cl][st];keys(x,('duration_seconds','declared_demand_unit_time'))
    dsec=x['duration_seconds'];check(type(dsec) is int and 0<=dsec<=d);w=decimal(x['declared_demand_unit_time'])
    e=seen['unique' if cl in ('forced','optional') else cl,st];e[0]+=dsec;e[1]+=w
    sd+=dsec;sm+=w
    rows.append([kind,ordinal,canon(spans).decode('ascii'),d,cl,st,dsec,x['declared_demand_unit_time'],unit,'seconds'])
  check(seen=={key:oracle[key] for key in seen} and sd==d)
  independent=sum(max(0,min(b,x['end'])-max(a,x['start']))*x['weight'] for a,b in spans for x in env['intervals'])
  check(sm==independent);mass+=sm;duration+=sd
 check(duration==n and mass==sum(max(0,min(n,x['end'])-max(0,x['start']))*x['weight'] for x in env['intervals']) and len(rows)==16*len(parts))
 return dict(headers=HEAD,rows=rows),dict(duration_seconds=duration,declared_demand_unit_time=str(mass),band_count=len(parts),cross_partition_rows=len(rows),independent_geometry_and_mask_status_conserved=True,independent_declared_demand_conserved=True)
def audit(request):
 keys(request,('ledger_request','ledger_stdout_sha256'));q=request['ledger_request'];pin=request['ledger_stdout_sha256']
 check(type(pin) is str and re.fullmatch('[a-f0-9]{64}',pin) is not None and len(canon(q))<=MAX_C)
 buffers=preflight()
 with tempfile.TemporaryDirectory(prefix='l09-table-transport-') as td:
  root=Path(td)
  for rel,b in buffers:
   p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
  c,h=run(root,C,q,MAX_C,1048576);check(h==pin)
  table,cons=assemble(q,c)
  encoded,eh=run(root,T,dict(operation='encode',table=table),524288,524288)
  keys(encoded,('transport','manifest'));manifest=encoded['manifest'];transport=encoded['transport']
  check(manifest['schema']=='l14-inert-table-v1' and manifest['table_sha256']==sha(canon(table)) and manifest['transport_sha256']==sha(transport.encode('ascii')) and manifest['rows']==len(table['rows']) and manifest['columns']==len(HEAD))
  decoded,dh=run(root,T,dict(operation='decode',transport=transport,manifest=manifest),524288,524288)
  check(canon(decoded)==canon(table))
 return dict(schema='pocket.lattice.l09.window_ledger_transport.v1',ledger_request_sha256=sha(canon(q)),ledger_stdout_sha256=h,l14_encode_stdout_sha256=eh,l14_decode_stdout_sha256=dh,inert_table=encoded,conservation=cons,scope='Exact supplied reporting-window cross-partition only; no observed data, actual load/capacity/timestamps, source authenticity, chart, allocation or dispatch.')
def main():
 try:
  check(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_IN+1);check(len(raw)<=MAX_IN)
  v=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=unique,parse_int=integer,parse_float=no,parse_constant=no)
  out=canon(audit(v))+b'\n';check(len(out)<=MAX_OUT);sys.stdout.buffer.write(out);return 0
 except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
 except (ValueError,TypeError,KeyError,IndexError,AttributeError,OverflowError,OSError,RecursionError,subprocess.TimeoutExpired):print('{"error":"INVALID_LEDGER_TRANSPORT"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
