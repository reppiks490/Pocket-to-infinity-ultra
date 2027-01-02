from pathlib import Path
from collections import Counter
import copy,base64,datetime,hashlib,itertools,json,shutil,subprocess,sys,tempfile,unittest
P=Path(__file__).resolve().parent;ROOT=P.parents[2];CLI=P/'quality_contract.py'
C=ROOT/'portable_lattice/l09/window-qualified-mask-ledger/window_ledger.py'
T=ROOT/'portable_lattice/l14/inert_table.py'
CLASSES=('forced','optional','duplicate','missing')
STATUS=('guaranteed_overload','possible_only_overload','no_overload_possible','unknown')
HEAD=['band_kind','band_ordinal','band_half_open_spans','band_duration_seconds','mask_class','envelope_status','duration_seconds','declared_demand_unit_time','declared_demand_unit','duration_unit']
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def load(name):return json.loads((P/(name+'.json')).read_bytes())
def call(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else canon(q),capture_output=True,timeout=180)
def sec(a,b):return int((datetime.datetime.fromisoformat(a.replace('Z','+00:00'))-datetime.datetime.fromisoformat(b.replace('Z','+00:00'))).total_seconds())
def dense(q):
 rq=q['ledger_request'];b=rq['qualified_request'];r=b['reconciliation_request']['range_request'];h=b['masked_runs_request']['alignment_request'];grid=h['grid']['request'];env=h['envelope']['request'];n=env['window'][1];step=grid['step_seconds']
 points=list(range(0,n,step));edges=[[i for i,v in enumerate(points) if sec(x['earliest'],grid['start'])<=v<sec(x['end_exclusive'],grid['start'])] for x in r['observations']]
 possibilities=[]
 for assignment in itertools.product(*[[None]+e for e in edges]):
  used=[x for x in assignment if x is not None]
  if len(used)==len(set(used)):possibilities.append(set(used))
 best=max(map(len,possibilities));sets=[x for x in possibilities if len(x)==best];counts=Counter(sec(t,grid['start']) for t in grid['observations'])
 result={}
 for a in range(n):
  j=a//step;v=points[j];count=counts[v];cl='missing' if count==0 else 'duplicate' if count>1 else 'forced' if all(j in k for k in sets) else 'optional'
  load=sum(x['weight'] for x in env['intervals'] if x['start']<=a<x['end'])
  cap=next((x for x in env['schedule'] if x['start']<=a<x['end']),None)
  stat='unknown' if cap is None else STATUS[0] if load>cap['max_capacity'] else STATUS[1] if load>cap['min_capacity'] else STATUS[2]
  label=next((i for i,x in enumerate(rq['windows']) if x['start']<=a<x['end']),-1)
  duration,demand=result.get((label,cl,stat),(0,0));result[label,cl,stat]=(duration+1,demand+load)
 return result
from fractions import Fraction
D=ROOT/'portable_lattice/l09/window-ledger-transport/transport.py';A=ROOT/'portable_lattice/l09/capacity-envelope/envelope.py';H=ROOT/'portable_lattice/l09/grid-envelope-alignment/grid_envelope_alignment.py';M=ROOT/'portable_lattice/l09/masked-envelope-runs/masked_runs.py';B=ROOT/'portable_lattice/l09/range-qualified-mask-runs/qualified_runs.py'
def receipt(p,q,lf=True):
 r=call(p,q);assert (r.returncode,r.stderr)==(0,b''),(r.returncode,r.stderr)
 assert canon(json.loads(r.stdout))+b'\n'==r.stdout
 return sha(r.stdout if lf else r.stdout[:-1])
def rebound(mode='tolerance'):
 q=load('synthetic-template');r=q['ledger_request'];b=r['qualified_request'];m=b['masked_runs_request'];h=m['alignment_request'];env=h['envelope'];a=env['request']
 a['schedule']=[dict(start=0,end=2,min_capacity=0,max_capacity=1),dict(start=4,end=5,min_capacity=0,max_capacity=8)]
 if mode=='zero':
  for x in a['intervals']:x['weight']=0
  a['schedule']=[dict(start=0,end=5,min_capacity=0,max_capacity=0)];r['windows']=[dict(start=0,end=2)]
 env['binding_sha256']=sha(canon(dict(units=env['units'],request=a)));env['receipt_sha256']=receipt(A,a,False)
 m['h_stdout_sha256']=receipt(H,h);b['masked_runs_stdout_sha256']=receipt(M,m);r['qualified_stdout_sha256']=receipt(B,b);q['ledger_stdout_sha256']=receipt(C,r)
 return q
def policy(d='2/3',m='2/3',ds=2147483647,mass='99999999999999999999999999999999'):
 return dict(minimum_qualified_duration_fraction=d,minimum_qualified_demand_fraction=m,maximum_unqualified_duration_seconds=ds,maximum_unqualified_demand_unit_time=mass)
def wrap(q,p=None,bands=None,unit=None):
 h=q['ledger_request']['qualified_request']['masked_runs_request']['alignment_request'];u=h['envelope']['units']
 return dict(transport_request=q,transport_stdout_sha256=receipt(D,q),expected_units=unit if unit is not None else u,required_band_ordinals=bands if bands is not None else [0],policy=p if p is not None else policy())
def good(q):
 r=call(CLI,q);assert (r.returncode,r.stderr)==(0,b''),(r.returncode,r.stderr)
 a=json.loads(r.stdout);assert b'L14_' not in r.stdout and b'synthetic-demand' not in r.stdout
 return a
def check(q):
 a=good(q);d=dense(q['transport_request']);groups={}
 for (label,cl,st),(duration,mass) in d.items():
  idx=('qualified' if cl in ('forced','optional') and st!='unknown' else 'unique_unknown' if cl in ('forced','optional') else 'nonunique_unknown' if st=='unknown' else 'nonunique_known')
  g=groups.setdefault(label,Counter());g[idx,'d']+=duration;g[idx,'m']+=mass
 combined=Counter()
 for g in groups.values():combined.update(g)
 required=[];p=q['policy'];unit=q['transport_request']['ledger_request']['qualified_request']['masked_runs_request']['alignment_request']['envelope']['units'];match=unit==q['expected_units']
 for z in a['bands']+[a['global']]:
  g=combined if 'band_ordinal' not in z else groups.get(z['band_ordinal'],Counter())
  for k,v in z['coverage_reasons'].items():assert (v['duration_seconds'],int(v['declared_demand_unit_time']))==(g[k,'d'],g[k,'m'])
  td=sum(g[k,'d'] for k in z['coverage_reasons']);tm=sum(g[k,'m'] for k in z['coverage_reasons'])
  f=Fraction(g['qualified','d'],td) if td else None;m=Fraction(g['qualified','m'],tm) if tm else None
  assert z['qualified_duration_fraction']==(str(f) if f is not None else None)
  assert z['qualified_demand_fraction']==(str(m) if m is not None else None)
  tests=dict(minimum_qualified_duration_fraction=None if f is None else f>=Fraction(p['minimum_qualified_duration_fraction']),minimum_qualified_demand_fraction=None if m is None else m>=Fraction(p['minimum_qualified_demand_fraction']),maximum_unqualified_duration_seconds=td-g['qualified','d']<=p['maximum_unqualified_duration_seconds'],maximum_unqualified_demand_unit_time=tm-g['qualified','m']<=int(p['maximum_unqualified_demand_unit_time']))
  assert z['checks']==(tests if match else None)
  status='unit_mismatch' if not match else 'fail' if False in tests.values() else 'withheld' if None in tests.values() else 'pass'
  assert z['status']==status
  if z.get('band_ordinal') in q['required_band_ordinals']:required.append(status)
 assert len(required)==len(q['required_band_ordinals'])
 assert a['contract_status']==('unit_mismatch' if not match else 'fail' if 'fail' in required else 'withheld' if 'withheld' in required else 'pass')
 return a
class Tests(unittest.TestCase):
 def test_exact_tolerance(self):
  d=rebound();a=check(wrap(d));b=check(wrap(d,policy('667/1000','2/3')))
  self.assertEqual(a['bands'][0]['qualified_duration_fraction'],'2/3');self.assertEqual(a['contract_status'],'pass');self.assertEqual(b['contract_status'],'fail')
 def test_nonunique_unknown_once(self):
  a=check(wrap(rebound(),policy('0','0'),[0,-1]));v=a['global'];self.assertEqual(v['unqualified_duration_seconds'],2);self.assertEqual(v['coverage_reasons']['nonunique_unknown']['duration_seconds'],2);self.assertEqual(v['coverage_reasons']['unique_unknown']['duration_seconds'],0)
 def test_zero_denominator_and_definite_precedence(self):
  d=rebound('zero');a=check(wrap(d));self.assertEqual(a['contract_status'],'withheld');self.assertEqual(a['bands'][0]['qualified_duration_fraction'],'1');self.assertIsNone(a['bands'][0]['qualified_demand_fraction'])
  b=check(wrap(d,policy('1','1',0,'0'),[-1,0]));self.assertEqual(b['contract_status'],'fail')
 def test_unit_mismatch_and_required_scope(self):
  d=rebound();a=check(wrap(d,unit=dict(duration='seconds',demand='other units')));self.assertEqual(a['contract_status'],'unit_mismatch');self.assertIsNone(a['bands'][0]['checks'])
  a=check(wrap(d,policy(),[-1]));self.assertEqual(a['contract_status'],'fail');self.assertEqual(a['bands'][0]['status'],'pass')
 def test_large_exact(self):
  a=good(wrap(load('synthetic-large-template'),policy('0','0'),[0,-1]))
  self.assertGreater(int(a['global']['declared_demand_unit_time']),2**53);self.assertEqual(int(a['global']['declared_demand_unit_time']),64*31622400*((1<<31)-1))
 def test_refusals(self):
  q=wrap(rebound())
  for f in (lambda x:x.update(transport_stdout_sha256='0'*64),lambda x:x.update(required_band_ordinals=[]),lambda x:x.update(required_band_ordinals=[0,0]),lambda x:x.update(required_band_ordinals=[9]),lambda x:x['policy'].update(minimum_qualified_duration_fraction='2/4'),lambda x:x['policy'].update(maximum_unqualified_demand_unit_time='01'),lambda x:x['policy'].update(maximum_unqualified_duration_seconds=True)):
   y=copy.deepcopy(q);f(y);r=call(CLI,y);self.assertEqual((r.returncode,r.stdout),(2,b''))
  for b in (b'{"x":0,"x":0}',b'\xff',b'{"x":1.0}'):
   r=call(CLI,b);self.assertEqual((r.returncode,r.stdout),(2,b''))
 def test_empty_complement(self):
  d=rebound();d['ledger_request']['windows']=[dict(start=0,end=5)];d['ledger_stdout_sha256']=receipt(C,d['ledger_request'])
  a=check(wrap(d,policy('0','0'),[-1]));self.assertEqual(a['contract_status'],'withheld');self.assertIsNone(a['bands'][-1]['qualified_duration_fraction']);self.assertIsNone(a['bands'][-1]['qualified_demand_fraction'])
 def test_all_literal_source_gates(self):
  q=wrap(rebound());relatives=['portable_lattice/l09/window-ledger-transport/transport.py','portable_lattice/l03/grid_coverage.py','portable_lattice/l03/range-point-reconciliation/reconcile.py','portable_lattice/l03/uncertain-grid/uncertain_grid.py','portable_lattice/l03/verified-grid-entry/verified_entry.py','portable_lattice/l09/capacity-envelope/envelope.py','portable_lattice/l09/grid-envelope-alignment/grid_envelope_alignment.py','portable_lattice/l09/interval_ledger.py','portable_lattice/l09/masked-envelope-runs/masked_runs.py','portable_lattice/l09/range-qualified-mask-runs/qualified_runs.py','portable_lattice/l09/window-qualified-mask-ledger/window_ledger.py','portable_lattice/l14/inert_table.py']
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);cli=root/CLI.relative_to(ROOT);cli.parent.mkdir(parents=True);shutil.copyfile(CLI,cli)
   for rel in relatives:
    p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/rel,p)
   (root/'unrelated.py').write_text('# inert unrelated source\n');a=call(cli,q);self.assertEqual((a.returncode,a.stdout),(0,call(CLI,q).stdout))
   for rel in relatives:
    p=root/rel;b=p.read_bytes();p.write_bytes(bytes([b[0]^1])+b[1:]);r=call(cli,q);self.assertEqual((r.returncode,r.stdout),(2,b''));p.write_bytes(b)
    p.unlink();r=call(cli,q);self.assertEqual((r.returncode,r.stdout),(2,b''));p.write_bytes(b)
if __name__=='__main__':unittest.main()
