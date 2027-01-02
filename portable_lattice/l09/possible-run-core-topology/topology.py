"""Fixed actual E/Q topology within supplied mathematical envelope runs."""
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
 ('portable_lattice/l09/run-fragment-transport/run_transport.py', 11207, '05359dc3521938534e24b71855e2d79b49d482d29a2ca8a5773dab2609689346'),
)
Q=PINS[8][0];T=PINS[10][0];E=PINS[11][0];MAX_IN=1061888;MAX_OUT=4*1024*1024;MAX_ROWS=4096
CLASSES=('forced','optional');MODES=('guaranteed_runs','possible_envelope_runs')
KINDS=('guaranteed_core','leading_extension','interior_bridge','trailing_extension','coreless_possible')
HEAD=['band_kind','band_ordinal','span_ordinal','mask_class','run_mode','whole_run_ordinal','whole_start','whole_end','whole_duration_seconds','fragment_start','fragment_end','fragment_duration_seconds']
class PinError(ValueError):pass
def check(x):
 if not x:raise ValueError('INVALID_CORE_TOPOLOGY')
def keys(x,v):check(type(x) is dict and set(x)==set(v))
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
 saved=[]
 for rel,n,h in PINS:
  p=ROOT/rel
  try:
   if any(x.is_symlink() for x in (p,*p.parents) if ROOT in (x,*x.parents)):raise PinError()
   with p.open('rb') as f:b=f.read(n+1)
  except OSError:raise PinError() from None
  if len(b)!=n or sha(b)!=h:raise PinError()
  saved.append((rel,b))
 return saved
def run(root,entry,q,limit,maximum):
 check(entry in (E,Q,T) and len(cj(q))<=limit)
 r=subprocess.run([sys.executable,'-I','-B',str(root/entry)],input=cj(q),capture_output=True,cwd=root,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=120)
 check(r.returncode==0 and not r.stderr and len(r.stdout)<=maximum)
 v=json.loads(r.stdout);check(cj(v)+b'\n'==r.stdout);return v,sha(r.stdout)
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
def intersect(a,b,u,v):return max(0,min(b,v)-max(a,u))
def band_label(i,parts):return ('complement',-1) if i==len(parts)-1 else ('window',i)
def fragments(a,b,parts):
 out=[]
 for i,spans in enumerate(parts):
  kind,ord=band_label(i,parts)
  for j,(u,v) in enumerate(spans):
   l,h=max(a,u),min(b,v)
   if l<h:out.append(dict(band_kind=kind,band_ordinal=ord,span_ordinal=j,start=l,end=h,duration_seconds=h-l))
 check(sum(x['duration_seconds'] for x in out)==b-a)
 return out
def scope(part,env):
 d=sum(b-a for a,b in part);k=sum(intersect(a,b,x['start'],x['end']) for a,b in part for x in env['schedule']);check(0<=k<=d)
 return dict(spans=[dict(start=a,end=b) for a,b in part],duration_seconds=d,known_seconds=k,unknown_seconds=d-k)
def exact_originals(q,n):
 out={}
 for cl in CLASSES:
  for mode in MODES:
   v=q['by_range_status'][cl][mode];ends=[];prev=-1;check(len(v['runs'])<=512)
   for r in v['runs']:
    a,b=r['start_offset_seconds'],r['end_offset_seconds'];check(type(a) is int and type(b) is int and 0<=a<b<=n and a>prev and r==interval(a,b));ends.append((a,b));prev=b
   check(v['run_count']==len(ends) and v['total_duration_seconds']==sum(b-a for a,b in ends));out[cl,mode]=ends
 return out
def verify_fragment_table(originals,parts,table):
 expected=[]
 for i,spans in enumerate(parts):
  kind,ord=band_label(i,parts)
  for cl in CLASSES:
   for mode in MODES:
    for j,(u,v) in enumerate(spans):
     for k,(a,b) in enumerate(originals[cl,mode]):
      l,h=max(a,u),min(b,v)
      if l<h:expected.append([kind,ord,j,cl,mode,k,a,b,b-a,l,h,h-l])
 check(table==dict(headers=HEAD,rows=expected));return len(expected)
def utc(s):return dt.datetime.strptime(s,'%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=dt.timezone.utc)
def sec(v):return v.days*86400+v.seconds
def exact_cells(q,n):
 align=q['masked_runs_request']['alignment_request'];env=align['envelope']['request'];grid=align['grid']['request'];begin=utc(grid['start']);step=grid['step_seconds'];check(type(step) is int and step>0 and env['window']==[0,n] and sec(utc(grid['end'])-begin)==n)
 buckets=(n+step-1)//step;check(buckets<=64)
 count=collections.Counter()
 for s in grid['observations']:
  j=sec(utc(s)-begin)
  if 0<=j<n and j%step==0:count[j//step]+=1
 cuts={0,n}|{j*step for j in range(buckets)}
 for x in env['intervals']:
  a,b=max(0,x['start']),min(n,x['end'])
  if a<b:cuts.update((a,b))
 for x in env['schedule']:cuts.update((x['start'],x['end']))
 cuts=sorted(cuts);check(len(cuts)-1<=512)
 cells=[]
 for a,b in zip(cuts,cuts[1:]):
  cap=[x for x in env['schedule'] if x['start']<=a<x['end']];check(len(cap)<=1)
  load=sum(x['weight'] for x in env['intervals'] if x['start']<=a<x['end'])
  status='unknown' if not cap else 'guaranteed_core' if load>cap[0]['max_capacity'] else 'possible_only' if load>cap[0]['min_capacity'] else 'no_overload'
  cells.append((a,b,count[a//step],status))
 return env,cells
def verify_cell_union(originals,cells):
 for a,b,count,status in cells:
  g=sum(intersect(a,b,l,u) for cl in CLASSES for l,u in originals[cl,'guaranteed_runs']);p=sum(intersect(a,b,l,u) for cl in CLASSES for l,u in originals[cl,'possible_envelope_runs'])
  check(g==((b-a) if count==1 and status=='guaranteed_core' else 0) and p==((b-a) if count==1 and status in ('guaranteed_core','possible_only') else 0))
def topology(originals,parts,cells):
 output={};total_rows=0
 for cl in CLASSES:
  gs=originals[cl,'guaranteed_runs'];ps=originals[cl,'possible_envelope_runs'];counts={k:0 for k in KINDS};used=set();runs=[]
  for j,(a,b) in enumerate(ps):
   cores=[(i,l,u) for i,(l,u) in enumerate(gs) if a<=l<u<=b]
   check(all(intersect(a,b,l,u)==0 or i in {v[0] for v in cores} for i,(l,u) in enumerate(gs)))
   pieces=[]
   if not cores:pieces.append(('coreless_possible',a,b,None))
   else:
    prev=a
    for k,(idx,l,u) in enumerate(cores):
     check(idx not in used);used.add(idx)
     if prev<l:pieces.append(('leading_extension' if k==0 else 'interior_bridge',prev,l,None))
     pieces.append(('guaranteed_core',l,u,idx));prev=u
    if prev<b:pieces.append(('trailing_extension',prev,b,None))
   check(pieces[0][1]==a and pieces[-1][2]==b and all(l[2]==r[1] for l,r in zip(pieces,pieces[1:])))
   rr=[]
   for kind,l,u,idx in pieces:
    check(l<u);duration=u-l;covered=0
    for x,y,count,status in cells:
     z=intersect(l,u,x,y)
     if z:check(count==1 and status==('guaranteed_core' if kind=='guaranteed_core' else 'possible_only'));covered+=z
    check(covered==duration);fs=fragments(l,u,parts);total_rows+=1+len(fs);check(total_rows<=MAX_ROWS)
    rr.append(dict(kind=kind,start=l,end=u,duration_seconds=duration,guaranteed_run_ordinal=idx,reporting_fragments=fs));counts[kind]+=duration
   runs.append(dict(possible_run_ordinal=j,start=a,end=b,duration_seconds=b-a,guaranteed_core_count=len(cores),segments=rr))
  check(used==set(range(len(gs))) and counts['guaranteed_core']==sum(b-a for a,b in gs) and sum(counts.values())==sum(b-a for a,b in ps))
  output[cl]=dict(guaranteed_run_count=len(gs),guaranteed_seconds=sum(b-a for a,b in gs),possible_run_count=len(ps),possible_seconds=sum(b-a for a,b in ps),segment_seconds=counts,runs=runs)
 return output
def audit(req):
 keys(req,('transport_request','transport_stdout_sha256'));tr=req['transport_request'];tp=pin(req['transport_stdout_sha256']);keys(tr,('ledger_request','ledger_stdout_sha256'));lr=tr['ledger_request'];keys(lr,('qualified_request','qualified_stdout_sha256','windows'))
 q=lr['qualified_request'];qp=pin(lr['qualified_stdout_sha256']); saved=preflight()
 with tempfile.TemporaryDirectory(prefix='l09-core-topology-') as td:
  root=Path(td)
  for rel,b in saved:
   p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
  e,eh=run(root,E,tr,1057792,4*1024*1024);check(eh==tp and e['schema']=='pocket.lattice.l09.run_fragment_transport.v1' and e['ledger_request_sha256']==sha(cj(lr)) and e['ledger_stdout_sha256']==pin(tr['ledger_stdout_sha256']) and e['qualified_stdout_sha256']==qp)
  z=e['tables']['fragments'];inert=z['inert_table'];table,dh=run(root,T,dict(operation='decode',**inert),5*1024*1024,2*1024*1024)
  check(dh==z['decode_stdout_sha256'] and sha(cj(table))==inert['manifest']['table_sha256'] and sha(inert['transport'].encode('ascii'))==inert['manifest']['transport_sha256'])
  qr,qh=run(root,Q,q,1049600,1048576);check(qh==qp and qr['schema']=='pocket.lattice.l09.range_qualified_mask_runs.v1' and qr['input_sha256']==sha(cj(q)))
 n=e['window_duration_seconds'];parts=partition(lr['windows'],n);originals=exact_originals(qr,n);verified=verify_fragment_table(originals,parts,table);env,cells=exact_cells(q,n);verify_cell_union(originals,cells);o=topology(originals,parts,cells)
 return dict(schema='pocket.lattice.l09.possible_run_core_topology.v1',transport_stdout_sha256=eh,ledger_stdout_sha256=tr['ledger_stdout_sha256'],qualified_stdout_sha256=qh,fragment_table_sha256=inert['manifest']['table_sha256'],fragment_decode_stdout_sha256=dh,verified_fragment_rows=verified,window_duration_seconds=n,windows=[scope(x,env) for x in parts[:-1]],complement=scope(parts[-1],env),by_mask_class=o,actual_timestamps_inferred=False,actual_overload_episode_inferred=False,actual_capacity_measured=False,actual_load_measured=False,joint_attainability_inferred=False,scope='Mathematical guaranteed cores nested in supplied possible envelope runs, exact declared coordinate intervals. Bridge is possible-only geometry, never realized connection, actual onset/recovery, allocation or operation.')
def main():
 try:
  check(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_IN+1);check(len(raw)<=MAX_IN);q=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=unique,parse_int=integer,parse_float=no,parse_constant=no)
  out=cj(audit(q))+b'\n';check(len(out)<=MAX_OUT);sys.stdout.buffer.write(out);return 0
 except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
 except (ValueError,TypeError,KeyError,IndexError,AttributeError,OverflowError,OSError,RecursionError,UnicodeError,subprocess.SubprocessError):print('{"error":"INVALID_CORE_TOPOLOGY"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
