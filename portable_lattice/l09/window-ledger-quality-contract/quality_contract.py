"""Explicit declared coverage contract on actual D transport."""
from fractions import Fraction
import collections,datetime as dt,hashlib,json,os,re,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS=(
 ('portable_lattice/l09/window-ledger-transport/transport.py',9458,'61deb0fccbfee2f81320d71a5831b942a1b3582f10135247405777f8da797df6'),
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
D=PINS[0][0];T=PINS[-1][0];MAX_D=1057792;MAX_IN=MAX_D+4096;MAX_OUT=524288
CLASSES=('forced','optional','duplicate','missing')
STATUS=('guaranteed_overload','possible_only_overload','no_overload_possible','unknown')
HEAD=['band_kind','band_ordinal','band_half_open_spans','band_duration_seconds','mask_class','envelope_status','duration_seconds','declared_demand_unit_time','declared_demand_unit','duration_unit']
class PinError(ValueError):pass
def check(ok):
 if not ok:raise ValueError('INVALID_QUALITY_CONTRACT')
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(pairs):
 d={}
 for k,v in pairs:check(k not in d);d[k]=v
 return d
def integer(s):check(s!='-0' and len(s)<=11);return int(s)
def no(_):raise ValueError('INVALID_QUALITY_CONTRACT')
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
 check(entry in (D,T))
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
REASONS=('qualified','unique_unknown','nonunique_known','nonunique_unknown')
def frac(x):
 check(type(x)is str and re.fullmatch(r'(?:0|[1-9][0-9]{0,6})(?:/[1-9][0-9]{0,6})?',x) is not None)
 v=Fraction(x);check(0<=v<=1 and str(v)==x and v.denominator<=1000000);return v
def valid_policy(p):
 keys(p,('minimum_qualified_duration_fraction','minimum_qualified_demand_fraction','maximum_unqualified_duration_seconds','maximum_unqualified_demand_unit_time'))
 frac(p['minimum_qualified_duration_fraction']);frac(p['minimum_qualified_demand_fraction'])
 check(type(p['maximum_unqualified_duration_seconds'])is int and 0<=p['maximum_unqualified_duration_seconds']<2**31)
 decimal(p['maximum_unqualified_demand_unit_time'])
def reason(cl,st):
 if cl in ('forced','optional','unique'):return 'unique_unknown' if st=='unknown' else 'qualified'
 return 'nonunique_unknown' if st=='unknown' else 'nonunique_known'
def empty():return {k:[0,0] for k in REASONS}
def add(a,b):return [a[0]+b[0],a[1]+b[1]]
def summarize(g,p,unit):
 d=sum(v[0] for v in g.values());mass=sum(v[1] for v in g.values());qd,qm=g['qualified'];ud,um=d-qd,mass-qm
 check(ud==sum(g[k][0] for k in REASONS[1:]) and um==sum(g[k][1] for k in REASONS[1:]))
 fd=Fraction(qd,d) if d else None;fm=Fraction(qm,mass) if mass else None
 checks=None
 if unit:
  checks=dict(minimum_qualified_duration_fraction=None if fd is None else fd>=frac(p['minimum_qualified_duration_fraction']),minimum_qualified_demand_fraction=None if fm is None else fm>=frac(p['minimum_qualified_demand_fraction']),maximum_unqualified_duration_seconds=ud<=p['maximum_unqualified_duration_seconds'],maximum_unqualified_demand_unit_time=um<=decimal(p['maximum_unqualified_demand_unit_time']))
 status='unit_mismatch' if not unit else 'fail' if False in checks.values() else 'withheld' if None in checks.values() else 'pass'
 return dict(duration_seconds=d,declared_demand_unit_time=str(mass),qualified_duration_seconds=qd,qualified_declared_demand_unit_time=str(qm),unqualified_duration_seconds=ud,unqualified_declared_demand_unit_time=str(um),
  qualified_duration_fraction=None if fd is None else str(fd),qualified_demand_fraction=None if fm is None else str(fm),
  coverage_reasons={k:dict(duration_seconds=v[0],declared_demand_unit_time=str(v[1])) for k,v in g.items()},checks=checks,status=status)
def independent(q,parts):
 b=q['ledger_request']['qualified_request'];h=b['masked_runs_request']['alignment_request'];grid=h['grid']['request'];env=h['envelope']['request'];n=env['window'][1]
 start=utc(grid['start']);step=grid['step_seconds'];check(secs(utc(grid['end'])-start)==n and step>0)
 size=(n+step-1)//step;check(size<=64)
 hits=collections.Counter(secs(utc(x)-start) for x in grid['observations'])
 cuts={0,n}|{j*step for j in range(size)}
 for x in env['intervals']:
  a,b=max(0,x['start']),min(n,x['end'])
  if a<b:cuts.update((a,b))
 for x in env['schedule']:cuts.update((x['start'],x['end']))
 for spans in parts:
  for x,y in spans:cuts.update((x,y))
 cuts=sorted(cuts);check(len(cuts)<=530);out=[]
 for spans in parts:
  g=empty();detail=collections.defaultdict(lambda:[0,0])
  for a,b in zip(cuts,cuts[1:]):
   if not any(l<=a and b<=r for l,r in spans):continue
   z=hits[(a//step)*step];cl='unique' if z==1 else 'missing' if z==0 else 'duplicate'
   load=sum(x['weight'] for x in env['intervals'] if x['start']<=a<x['end'])
   caps=[x for x in env['schedule'] if x['start']<=a<x['end']];check(len(caps)<=1)
   st='unknown' if not caps else STATUS[0] if load>caps[0]['max_capacity'] else STATUS[1] if load>caps[0]['min_capacity'] else STATUS[2]
   v=[b-a,(b-a)*load];key=reason(cl,st);g[key]=add(g[key],v);detail[cl,st]=add(detail[cl,st],v)
  check(sum(v[0] for v in g.values())==sum(b-a for a,b in spans))
  direct_mass=sum(max(0,min(r,x['end'])-max(l,x['start']))*x['weight'] for l,r in spans for x in env['intervals'])
  check(sum(v[1] for v in g.values())==direct_mass)
  out.append((g,detail))
 return out
def audit(x):
 keys(x,('transport_request','transport_stdout_sha256','expected_units','required_band_ordinals','policy'))
 q=x['transport_request'];keys(q,('ledger_request','ledger_stdout_sha256'));pin=x['transport_stdout_sha256'];check(type(pin)is str and re.fullmatch('[0-9a-f]{64}',pin) is not None and len(canon(q))<=MAX_D)
 expected=x['expected_units'];keys(expected,('duration','demand'));check(expected['duration']=='seconds' and type(expected['demand'])is str and 1<=len(expected['demand'].encode('utf-8'))<=128)
 p=x['policy'];valid_policy(p);required=x['required_band_ordinals'];check(type(required)is list and 1<=len(required)<=9 and all(type(i)is int for i in required) and len(required)==len(set(required)))
 held=preflight()
 with tempfile.TemporaryDirectory(prefix='l09-coverage-contract-') as td:
  root=Path(td)
  for rel,b in held:
   pth=root/rel;pth.parent.mkdir(parents=True,exist_ok=True);pth.write_bytes(b)
  a,h=run(root,D,q,MAX_D,524288);check(h==pin and a['schema']=='pocket.lattice.l09.window_ledger_transport.v1' and a['ledger_request_sha256']==sha(canon(q['ledger_request'])) and a['ledger_stdout_sha256']==q['ledger_stdout_sha256'])
  rec=a['inert_table'];keys(rec,('transport','manifest'))
  table,dh=run(root,T,dict(operation='decode',**rec),524288,524288);check(dh==a['l14_decode_stdout_sha256'] and rec['manifest']['table_sha256']==sha(canon(table)))
 keys(table,('headers','rows'));check(table['headers']==HEAD)
 r=q['ledger_request'];env=r['qualified_request']['masked_runs_request']['alignment_request']['envelope'];unit=env['units'];check(unit['duration']=='seconds')
 n=env['request']['window'][1];check(env['request']['window']==[0,n]);parts=partition(r['windows'],n);ordinals=list(range(len(parts)-1))+[-1]
 check(set(required)<=set(ordinals) and len(table['rows'])==16*len(parts));unit_match=canon(expected)==canon(unit)
 # Independent exact grid and demand geometry does not derive force/optional
 # distinction (both are mathematical unique); actual D already proves it.
 oracle=independent(q,parts);groups={};details={};seen=set()
 for row in table['rows']:
  check(type(row)is list and len(row)==10)
  kind,i,spans,d,cl,st,v,m,u,du=row
  check(type(i)is int and i in ordinals and kind==('complement' if i==-1 else 'window'))
  j=ordinals.index(i);b=parts[j];check(spans==canon(b).decode('ascii') and type(d)is int and d==sum(y-x for x,y in b))
  check(type(cl)is str and cl in CLASSES and type(st)is str and st in STATUS and type(v)is int and 0<=v<=d and u==unit['demand'] and du=='seconds')
  mass=decimal(m);check((i,cl,st) not in seen);seen.add((i,cl,st))
  g=groups.setdefault(i,empty());k=reason(cl,st);g[k]=add(g[k],[v,mass])
  det=details.setdefault(i,collections.defaultdict(lambda:[0,0]));key=('unique' if cl in ('forced','optional') else cl,st);det[key]=add(det[key],[v,mass])
 check(len(seen)==len(parts)*16);total=empty();out=[]
 for i,(g,det) in zip(ordinals,oracle):
  check(groups[i]==g and all(details[i][k]==det[k] for k in details[i]) and all(details[i][k]==det[k] for k in det))
  for k,v in g.items():total[k]=add(total[k],v)
  out.append(dict(band_ordinal=i,required=i in required,**summarize(g,p,unit_match)))
 glob=summarize(total,p,unit_match);cons=a['conservation']
 check(cons['duration_seconds']==glob['duration_seconds']==n and cons['declared_demand_unit_time']==glob['declared_demand_unit_time'] and cons['band_count']==len(parts) and cons['cross_partition_rows']==len(table['rows']) and cons['independent_geometry_and_mask_status_conserved'] is True and cons['independent_declared_demand_conserved'] is True)
 required_states=[z['status'] for z in out if z['required']]
 result='unit_mismatch' if not unit_match else 'fail' if 'fail' in required_states else 'withheld' if 'withheld' in required_states else 'pass'
 return dict(schema='pocket.lattice.l09.window_ledger_quality_contract.v1',input_sha256=sha(canon(x)),transport_request_sha256=sha(canon(q)),transport_stdout_sha256=pin,units_match=unit_match,contract_status=result,bands=out,**{'global':glob},coverage_partition_conserved=True,scope='Exact declared arithmetic label sufficiency on required reporting bands only. Qualified means unique declared grid label AND known supplied capacity, not measured quality; global is diagnostic. No allocation or dispatch.',actual_quality_verified=False,actual_observation_verified=False,actual_capacity_measured=False,resource_allocation_performed=False)
def main():
 try:
  check(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_IN+1);check(len(raw)<=MAX_IN)
  q=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=unique,parse_int=integer,parse_float=no,parse_constant=no);check(len(canon(q))<=MAX_IN)
  out=canon(audit(q))+b'\n';check(len(out)<=MAX_OUT);sys.stdout.buffer.write(out);return 0
 except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
 except (ValueError,TypeError,KeyError,IndexError,UnicodeError,OverflowError,RecursionError,OSError,subprocess.SubprocessError):print('{"error":"INVALID_QUALITY_CONTRACT"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
