"""Exact before/after declared coverage contract reconciliation."""
from fractions import Fraction
import collections,datetime as dt,hashlib,json,os,re,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS=(
 ('portable_lattice/l09/window-ledger-quality-contract/quality_contract.py',13213,'8a6168c5cc6db7047db42dfbf3f70b4d222ffc6acbf20804b44ab099c156efd5'),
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
J=PINS[0][0];MAX_J=1057792+4096;MAX_IN=2*MAX_J+4096;MAX_OUT=2*1048576
CLASSES=('forced','optional','duplicate','missing')
STATUS=('guaranteed_overload','possible_only_overload','no_overload_possible','unknown')
HEAD=['band_kind','band_ordinal','band_half_open_spans','band_duration_seconds','mask_class','envelope_status','duration_seconds','declared_demand_unit_time','declared_demand_unit','duration_unit']
class PinError(ValueError):pass
def check(ok):
 if not ok:raise ValueError('INVALID_COVERAGE_REGRESSION')
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(pairs):
 d={}
 for k,v in pairs:check(k not in d);d[k]=v
 return d
def integer(s):check(s!='-0' and len(s)<=11);return int(s)
def no(_):raise ValueError('INVALID_COVERAGE_REGRESSION')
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
 check(entry==J)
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
def producer(q):
 r=q['transport_request']['ledger_request'];h=r['qualified_request']['masked_runs_request']['alignment_request'];return r,h['grid']['request'],h['envelope']['request'],h['envelope']['units']
def validate(q):
 keys(q,('before_request','before_stdout_sha256','after_request','after_stdout_sha256'))
 before,after=q['before_request'],q['after_request']
 for key in ('before_stdout_sha256','after_stdout_sha256'):
  h=q[key];check(type(h)is str and re.fullmatch('[0-9a-f]{64}',h) is not None)
 for key in ('policy','required_band_ordinals','expected_units'):check(canon(before[key])==canon(after[key]))
 valid_policy(before['policy']);br,bg,be,bu=producer(before);ar,ag,ae,au=producer(after)
 check(canon(bu)==canon(au) and bu['duration']=='seconds')
 check(canon(br['windows'])==canon(ar['windows']) and canon(be['window'])==canon(ae['window']))
 check(all(canon(bg[k])==canon(ag[k]) for k in ('start','end','step_seconds')))
 return before,after,br,bg,be,ag,ae,bu
def actual(q,before,after):
 held=preflight();out=[]
 with tempfile.TemporaryDirectory(prefix='l09-reviewed-regression-') as td:
  root=Path(td)
  for rel,b in held:
   p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
  for side,r in (('before',before),('after',after)):
   a,h=run(root,J,r,MAX_J,524288)
   check(h==q[side+'_stdout_sha256'] and a['schema']=='pocket.lattice.l09.window_ledger_quality_contract.v1' and a['input_sha256']==sha(canon(r)) and a['transport_request_sha256']==sha(canon(r['transport_request'])) and a['transport_stdout_sha256']==r['transport_stdout_sha256'] and a['coverage_partition_conserved'] is True)
   check(all(a[k] is False for k in ('actual_quality_verified','actual_observation_verified','actual_capacity_measured','resource_allocation_performed')));out.append(a)
 return out
def sweep(parts,bg,be,ag,ae):
 n=be['window'][1];step=bg['step_seconds'];origin=utc(bg['start']);check(secs(utc(bg['end'])-origin)==n and step>0)
 size=(n+step-1)//step;check(size<=64);hits=[collections.Counter(secs(utc(x)-origin) for x in grid['observations']) for grid in (bg,ag)]
 cuts={0,n}|{j*step for j in range(size)}
 for env in (be,ae):
  for x in env['intervals']:
   a,b=max(0,x['start']),min(n,x['end'])
   if a<b:cuts.update((a,b))
  for x in env['schedule']:cuts.update((x['start'],x['end']))
 for spans in parts:
  for a,b in spans:cuts.update((a,b))
 cuts=sorted(cuts);check(len(cuts)<=1025);out=[]
 for spans in parts:
  g={(x,y):[0,0,0] for x in REASONS for y in REASONS}
  for a,b in zip(cuts,cuts[1:]):
   if not any(l<=a and b<=r for l,r in spans):continue
   reasons=[];mass=[];d=b-a
   for hit,env in zip(hits,(be,ae)):
    unique=hit[(a//step)*step]==1;known=any(x['start']<=a<x['end'] for x in env['schedule'])
    reasons.append('qualified' if unique and known else 'unique_unknown' if unique else 'nonunique_known' if known else 'nonunique_unknown')
    mass.append(d*sum(x['weight'] for x in env['intervals'] if x['start']<=a<x['end']))
   v=g[tuple(reasons)];v[0]+=d;v[1]+=mass[0];v[2]+=mass[1]
  check(sum(v[0] for v in g.values())==sum(b-a for a,b in spans))
  for i,env in enumerate((be,ae),1):
   direct=sum(max(0,min(r,x['end'])-max(l,x['start']))*x['weight'] for l,r in spans for x in env['intervals'])
   check(sum(v[i] for v in g.values())==direct)
  out.append(g)
 return out
def margins(g):
 b=empty();a=empty()
 for (x,y),v in g.items():
  b[x]=add(b[x],[v[0],v[1]]);a[y]=add(a[y],[v[0],v[2]])
 return b,a
def transition(a,b):
 if a=='unit_mismatch' or b=='unit_mismatch':check(a==b=='unit_mismatch');return 'unit_mismatch'
 if a==b:return 'stable_'+a
 return {('pass','fail'):'definite_regression',('fail','pass'):'definite_recovery',('pass','withheld'):'qualification_lost',('withheld','pass'):'qualification_gained',('withheld','fail'):'newly_definite_fail',('fail','withheld'):'failure_unresolved'}[a,b]
def clause(v):check(v is None or type(v)is bool);return 'withheld' if v is None else 'pass' if v else 'fail'
def summarize_transition(g,ab,aa,p,unit):
 b,a=margins(g);before=summarize(b,p,unit);after=summarize(a,p,unit)
 check(all(ab[k]==v for k,v in before.items()) and all(aa[k]==v for k,v in after.items()))
 clauses={}
 for k in p:
  clauses[k]='unit_mismatch' if not unit else transition(clause(before['checks'][k]),clause(after['checks'][k]))
 rows=[dict(before_reason=x,after_reason=y,duration_seconds=v[0],before_declared_demand_unit_time=str(v[1]),after_declared_demand_unit_time=str(v[2]),declared_demand_delta=str(v[2]-v[1])) for (x,y),v in g.items()]
 return dict(before_status=before['status'],after_status=after['status'],status_transition=transition(before['status'],after['status']),clause_transitions=clauses,reason_transitions=rows,before_declared_demand_unit_time=before['declared_demand_unit_time'],after_declared_demand_unit_time=after['declared_demand_unit_time'],declared_demand_delta=str(int(after['declared_demand_unit_time'])-int(before['declared_demand_unit_time'])))
def audit(q):
 before,after,br,bg,be,ag,ae,units=validate(q);rb,ra=actual(q,before,after)
 match=canon(before['expected_units'])==canon(units);check(rb['units_match']==ra['units_match']==match)
 parts=partition(br['windows'],be['window'][1]);ordinals=list(range(len(parts)-1))+[-1]
 required=before['required_band_ordinals'];check(set(required)<=set(ordinals) and len(rb['bands'])==len(ra['bands'])==len(parts))
 g=sweep(parts,bg,be,ag,ae);globalg={(x,y):[0,0,0] for x in REASONS for y in REASONS};bands=[]
 for i,m,b,a in zip(ordinals,g,rb['bands'],ra['bands']):
  check(b['band_ordinal']==a['band_ordinal']==i and b['required']==a['required']==(i in required))
  bands.append(dict(band_ordinal=i,required=i in required,**summarize_transition(m,b,a,before['policy'],match)))
  for k,v in m.items():globalg[k]=[a+b for a,b in zip(globalg[k],v)]
 check(sum(v[0] for v in globalg.values())==be['window'][1])
 for i,env in enumerate((be,ae),1):
  check(sum(v[i] for v in globalg.values())==sum(max(0,min(be['window'][1],x['end'])-max(0,x['start']))*x['weight'] for x in env['intervals']))
 glob=summarize_transition(globalg,rb['global'],ra['global'],before['policy'],match)
 def aggregate(field):
  states=[x[field] for x in bands if x['required']]
  return 'unit_mismatch' if not match else 'fail' if 'fail' in states else 'withheld' if 'withheld' in states else 'pass'
 bs,aas=aggregate('before_status'),aggregate('after_status');check(bs==rb['contract_status'] and aas==ra['contract_status'])
 return dict(schema='pocket.lattice.l09.window_coverage_regression.v1',input_sha256=sha(canon(q)),before_request_sha256=sha(canon(before)),after_request_sha256=sha(canon(after)),before_stdout_sha256=q['before_stdout_sha256'],after_stdout_sha256=q['after_stdout_sha256'],units_match=match,before_contract_status=bs,after_contract_status=aas,contract_transition=transition(bs,aas),bands=bands,**{'global':glob},reason_transition_conserved=True,
 scope='Independent declared coverage-contract comparisons on explicit common coordinate grid and reporting bands. Separate before/after declared mass; not actual source continuity, quality, measurement or causal attribution.',actual_quality_verified=False,actual_observation_verified=False,actual_capacity_measured=False,resource_allocation_performed=False,source_continuity_inferred=False)
def main():
 try:
  check(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_IN+1);check(len(raw)<=MAX_IN)
  q=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=unique,parse_int=integer,parse_float=no,parse_constant=no);check(len(canon(q))<=MAX_IN)
  out=canon(audit(q))+b'\n';check(len(out)<=MAX_OUT);sys.stdout.buffer.write(out);return 0
 except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
 except (ValueError,TypeError,KeyError,IndexError,UnicodeError,OverflowError,RecursionError,OSError,subprocess.SubprocessError):print('{"error":"INVALID_COVERAGE_REGRESSION"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
