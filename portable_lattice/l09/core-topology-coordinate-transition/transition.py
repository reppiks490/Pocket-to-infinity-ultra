"""Fixed compatible-G declared coordinate topology transition."""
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
 ('portable_lattice/l09/possible-run-core-topology/topology.py', 12316, 'a81da8246fd12b0c3667e4d7880f6a1bc0cb4a41131dfdcea4f6a588efc2435e'),
)
G=PINS[12][0];A=PINS[3][0];MAX_IN=2127872;MAX_OUT=4*1024*1024;MAX_CELLS=2048
CLASSES=('forced','optional','duplicate','missing')
KINDS=('guaranteed_core','leading_extension','interior_bridge','trailing_extension','coreless_possible')
UNKNOWN=('unknown','nonmask_unknown')
class PinError(ValueError):pass
def check(x):
 if not x:raise ValueError('INVALID_TOPOLOGY_TRANSITION')
def keys(x,k):check(type(x) is dict and set(x)==set(k))
def cj(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(x):return hashlib.sha256(x).hexdigest()
def pin(x):check(type(x) is str and re.fullmatch('[0-9a-f]{64}',x) is not None);return x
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
def run(root,entry,q,p,limit,maximum):
 check(entry in (G,A) and len(cj(q))<=limit)
 r=subprocess.run([sys.executable,'-I','-B',str(root/entry)],input=cj(q),capture_output=True,cwd=root,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=180)
 check(r.returncode==0 and not r.stderr and len(r.stdout)<=maximum and sha(r.stdout)==pin(p));v=json.loads(r.stdout);check(cj(v)+b'\n'==r.stdout);return v
def unpack(x):
 keys(x,('transport_request','transport_stdout_sha256'));tr=x['transport_request'];keys(tr,('ledger_request','ledger_stdout_sha256'));lr=tr['ledger_request'];keys(lr,('qualified_request','qualified_stdout_sha256','windows'));q=lr['qualified_request'];keys(q,('reconciliation_request','reconciliation_stdout_sha256','masked_runs_request','masked_runs_stdout_sha256'))
 m=q['masked_runs_request'];keys(m,('alignment_request','h_stdout_sha256','minimum_duration_seconds'));h=m['alignment_request'];keys(h,('grid','envelope','mask'));e=h['envelope'];keys(e,('request','units','binding_sha256','receipt_sha256'));env=e['request'];keys(env,('window','intervals','schedule'))
 # Fixed exact comparison, excluding only capacity schedule and its derived producer receipts.
 common=dict(reconciliation_request=q['reconciliation_request'],reconciliation_stdout_sha256=q['reconciliation_stdout_sha256'],grid=h['grid'],mask=h['mask'],units=e['units'],window=env['window'],intervals=env['intervals'],thresholds=m['minimum_duration_seconds'],windows=lr['windows'])
 return common,env,q
def utc(s):return dt.datetime.strptime(s,'%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=dt.timezone.utc)
def sec(d):return d.days*86400+d.seconds
def grid_classes(common,a):
 grid=common['grid']['request'];begin=utc(grid['start']);n=sec(utc(grid['end'])-begin);step=grid['step_seconds'];check(type(step) is int and step>0 and 0<=n<2**31 and common['window']==[0,n])
 nb=(n+step-1)//step;check(nb<=64 and a['expected_buckets']==nb and len(a['buckets'])==nb)
 counts=collections.Counter()
 for v in grid['observations']:
  d=sec(utc(v)-begin)
  if 0<=d<n and d%step==0:counts[d//step]+=1
 cls=[]
 for j,x in enumerate(a['buckets']):
  check(x['index']==j)
  k=counts[j];c='missing' if k==0 else 'duplicate' if k>1 else x['status'];check(c in CLASSES);cls.append(c)
 return n,step,cls
def cells(env,n,step,classes):
 cuts={0,n}|{j*step for j in range(len(classes))}
 for x in env['intervals']:
  l,u=max(0,x['start']),min(n,x['end'])
  if l<u:cuts.update((l,u))
 for x in env['schedule']:cuts.update((x['start'],x['end']))
 cuts=sorted(cuts);check(len(cuts)-1<=512)
 out=[]
 for a,b in zip(cuts,cuts[1:]):
  cl=classes[a//step];cap=[x for x in env['schedule'] if x['start']<=a<x['end']];check(len(cap)<=1)
  load=sum(x['weight'] for x in env['intervals'] if x['start']<=a<x['end'])
  if cl not in ('forced','optional'):role='nonmask_known' if cap else 'nonmask_unknown'
  elif not cap:role='unknown'
  elif load>cap[0]['max_capacity']:role='G'
  elif load>cap[0]['min_capacity']:role='P'
  else:role='known_nonoverload'
  out.append((a,b,cl,role))
 return out
def merged(c,cl,allow):
 runs=[]
 for a,b,k,s in c:
  if k!=cl or s not in allow:continue
  if runs and runs[-1][1]==a:runs[-1]=(runs[-1][0],b)
  else:runs.append((a,b))
 return runs
def topology(c,actual):
 rolemap=[]
 for cl in ('forced','optional'):
  gs=merged(c,cl,{'G'});ps=merged(c,cl,{'G','P'});actualcl=actual['by_mask_class'][cl]
  check(actualcl['guaranteed_run_count']==len(gs) and actualcl['possible_run_count']==len(ps) and actualcl['guaranteed_seconds']==sum(b-a for a,b in gs) and actualcl['possible_seconds']==sum(b-a for a,b in ps))
  check(len(actualcl['runs'])==len(ps));totals={k:0 for k in KINDS};used=set()
  for j,(a,b) in enumerate(ps):
   inside=[(i,l,u) for i,(l,u) in enumerate(gs) if a<=l<u<=b];pieces=[]
   if not inside:pieces.append(('coreless_possible',a,b,None))
   else:
    prev=a
    for k,(idx,l,u) in enumerate(inside):
     check(idx not in used);used.add(idx)
     if prev<l:pieces.append(('leading_extension' if k==0 else 'interior_bridge',prev,l,None))
     pieces.append(('guaranteed_core',l,u,idx));prev=u
    if prev<b:pieces.append(('trailing_extension',prev,b,None))
   r=actualcl['runs'][j];check(r['possible_run_ordinal']==j and r['start']==a and r['end']==b and r['duration_seconds']==b-a and r['guaranteed_core_count']==len(inside))
   check([(z['kind'],z['start'],z['end'],z['guaranteed_run_ordinal']) for z in r['segments']]==pieces)
   for k,l,u,_ in pieces:totals[k]+=u-l;rolemap.append((l,u,cl,k))
  check(used==set(range(len(gs))) and totals==actualcl['segment_seconds'])
 # Replace G/P cells with direct reconstructed exact role; independent topology boundaries are already original cell boundaries.
 out=[]
 for a,b,cl,s in c:
  if s in ('G','P'):
   roles=[k for l,u,kcl,k in rolemap if kcl==cl and l<=a<b<=u];check(len(roles)==1);role=roles[0]
  else:role=s
  if out and out[-1][1]==a and out[-1][2:]==(cl,role):out[-1]=(out[-1][0],b,cl,role)
  else:out.append((a,b,cl,role))
 return out
def partition(w,n):
 check(type(w) is list and len(w)<=8 and (w or n==0));parts=[];rest=[];prev=0
 for x in w:
  keys(x,('start','end'));a,b=x['start'],x['end'];check(type(a) is int and type(b) is int and prev<=a<b<=n)
  if prev<a:rest.append((prev,a))
  parts.append([(a,b)]);prev=b
 if prev<n:rest.append((prev,n))
 check(sum(b-a for s in parts+[rest] for a,b in s)==n);return parts+[rest]
def span(a,b):return dict(start=a,end=b)
def band(part,rows):
 counts=collections.Counter();bm=collections.Counter();am=collections.Counter();d=sum(b-a for a,b in part)
 for a,b in part:
  for l,u,cl,r,s in rows:
   z=max(0,min(b,u)-max(a,l))
   if z:counts[cl,r,s]+=z;bm[cl,r]+=z;am[cl,s]+=z
 check(sum(counts.values())==d)
 def marginal(x):return [dict(mask_class=k,role=r,duration_seconds=v) for (k,r),v in sorted(x.items())]
 return dict(spans=[span(a,b) for a,b in part],duration_seconds=d,transitions=[dict(mask_class=k,before_role=r,after_role=s,duration_seconds=v) for (k,r,s),v in sorted(counts.items())],before_role_seconds=marginal(bm),after_role_seconds=marginal(am),before_unknown_seconds=sum(v for (k,r),v in bm.items() if r in UNKNOWN),after_unknown_seconds=sum(v for (k,r),v in am.items() if r in UNKNOWN))
def audit(data):
 keys(data,('before_topology_request','before_stdout_sha256','after_topology_request','after_stdout_sha256'));b=data['before_topology_request'];a=data['after_topology_request'];bp=pin(data['before_stdout_sha256']);ap=pin(data['after_stdout_sha256'])
 common,be,bq=unpack(b);other,ae,aq=unpack(a);check(cj(common)==cj(other))
 saved=preflight()
 with tempfile.TemporaryDirectory(prefix='l09-topology-transition-') as td:
  root=Path(td)
  for rel,raw in saved:
   p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
  bg=run(root,G,b,bp,1061888,MAX_OUT);ag=run(root,G,a,ap,1061888,MAX_OUT)
  br=common['reconciliation_request'];ar=run(root,A,br['range_request'],br['range_stdout_sha256'],262144,1048576)
 check(ar['schema']=='pocket.lattice.l03.uncertain_grid.v1' and ar['input_sha256']==sha(cj(br['range_request'])))
 n,step,cls=grid_classes(common,ar)
 for g,req,q in ((bg,b,bq),(ag,a,aq)):
  check(g['schema']=='pocket.lattice.l09.possible_run_core_topology.v1' and g['transport_stdout_sha256']==req['transport_stdout_sha256'] and g['ledger_stdout_sha256']==req['transport_request']['ledger_stdout_sha256'] and g['qualified_stdout_sha256']==req['transport_request']['ledger_request']['qualified_stdout_sha256'] and g['window_duration_seconds']==n)
  check(all(g[k] is False for k in ('actual_capacity_measured','actual_load_measured','actual_timestamps_inferred','actual_overload_episode_inferred','joint_attainability_inferred')))
 br=topology(cells(be,n,step,cls),bg);ar=topology(cells(ae,n,step,cls),ag)
 cuts=sorted({0,n}|{z for l,u,_,_ in br+ar for z in (l,u)});check(len(cuts)-1<=MAX_CELLS);rows=[]
 for l,u in zip(cuts,cuts[1:]):
  bmatch=[(k,s) for a,b,k,s in br if a<=l<u<=b];amatch=[(k,s) for a,b,k,s in ar if a<=l<u<=b];check(len(bmatch)==len(amatch)==1 and bmatch[0][0]==amatch[0][0])
  k,s=bmatch[0];t=amatch[0][1]
  if rows and rows[-1][1]==l and rows[-1][2:]==(k,s,t):rows[-1]=(rows[-1][0],u,k,s,t)
  else:rows.append((l,u,k,s,t))
 parts=partition(common['windows'],n);bands=[band(x,rows) for x in parts];whole=band([(0,n)] if n else [],rows)
 check(sum(x['duration_seconds'] for x in bands)==n)
 for j,x in enumerate(bands):
  for side,g in (('before',bg),('after',ag)):
   z=(g['windows']+[g['complement']])[j];check(x['duration_seconds']==z['duration_seconds'] and x[side+'_unknown_seconds']==z['unknown_seconds'])
 check(collections.Counter({(x['mask_class'],x['before_role'],x['after_role']):x['duration_seconds'] for x in whole['transitions']})==sum((collections.Counter({(x['mask_class'],x['before_role'],x['after_role']):x['duration_seconds'] for x in b['transitions']}) for b in bands),collections.Counter()))
 changes=[dict(start=l,end=u,mask_class=k,before_role=s,after_role=t,duration_seconds=u-l) for l,u,k,s,t in rows if s!=t]
 return dict(schema='pocket.lattice.l09.core_topology_coordinate_transition.v1',common_binding_sha256=sha(cj(common)),before_stdout_sha256=bp,after_stdout_sha256=ap,window_duration_seconds=n,windows=bands[:-1],complement=bands[-1],global_=whole,changed_regions=changes,actual_timestamps_inferred=False,actual_capacity_measured=False,actual_load_measured=False,actual_overload_episode_inferred=False,cross_scenario_run_identity_inferred=False,joint_attainability_inferred=False,scope='Exact same-grid declared coordinate role intersections; no cross-scenario run identity or realized overload/operation.')
def main():
 try:
  check(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_IN+1);check(len(raw)<=MAX_IN);q=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=unique,parse_int=integer,parse_float=no,parse_constant=no)
  z=audit(q);z['global']=z.pop('global_');out=cj(z)+b'\n';check(len(out)<=MAX_OUT);sys.stdout.buffer.write(out);return 0
 except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
 except (ValueError,TypeError,KeyError,IndexError,AttributeError,OverflowError,OSError,RecursionError,UnicodeError,subprocess.SubprocessError):print('{"error":"INVALID_TOPOLOGY_TRANSITION"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
