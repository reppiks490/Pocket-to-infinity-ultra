from pathlib import Path
from collections import Counter
from fractions import Fraction
import copy,datetime,hashlib,json,shutil,subprocess,sys,tempfile,unittest
P=Path(__file__).resolve().parent;ROOT=P.parents[2];CLI=P/'refinement.py'
def module(path):return ROOT/('portable_lattice/l09/'+path)
J=module('window-ledger-quality-contract/quality_contract.py');D=module('window-ledger-transport/transport.py');C=module('window-qualified-mask-ledger/window_ledger.py')
A=module('capacity-envelope/envelope.py');H=module('grid-envelope-alignment/grid_envelope_alignment.py');M=module('masked-envelope-runs/masked_runs.py');B=module('range-qualified-mask-runs/qualified_runs.py')
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def call(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else canon(q),capture_output=True,timeout=180)
def actual(p,q):
 r=call(p,q);assert (r.returncode,r.stderr)==(0,b''),(r.returncode,r.stderr);a=json.loads(r.stdout);assert canon(a)+b'\n'==r.stdout
 return a,sha(r.stdout)
def policy(f='3/5',cap=2147483647,mass='99999999999999999999999999999999'):
 return dict(minimum_qualified_duration_fraction=f,minimum_qualified_demand_fraction=f,maximum_unqualified_duration_seconds=cap,maximum_unqualified_demand_unit_time=mass)
def base(mode='mixed'):
 q=json.loads((P/('synthetic-wide.json' if mode=='wide' else 'synthetic-base.json')).read_bytes())
 if mode=='zero':
  r=q['transport_request']['ledger_request'];b=r['qualified_request'];m=b['masked_runs_request'];h=m['alignment_request'];env=h['envelope'];a=env['request'];a['intervals'][0]['end']=2
  env['binding_sha256']=sha(canon(dict(units=env['units'],request=a)));ar=call(A,a);assert ar.returncode==0;env['receipt_sha256']=sha(ar.stdout[:-1])
  m['h_stdout_sha256']=actual(H,h)[1];b['masked_runs_stdout_sha256']=actual(M,m)[1];r['qualified_stdout_sha256']=actual(B,b)[1]
 return q
def wrap(original,edges,p,unit=None):
 q=copy.deepcopy(original);r=q['transport_request']['ledger_request'];r['windows']=[dict(start=a,end=b) for a,b in zip(edges,edges[1:])];q['transport_request']['ledger_stdout_sha256']=actual(C,r)[1];q['transport_stdout_sha256']=actual(D,q['transport_request'])[1];q['required_band_ordinals']=list(range(len(edges)-1));q['policy']=p
 if unit is not None:q['expected_units']=unit
 return q,actual(J,q)[1]
def pair(mode='mixed',coarse=(0,5),fine=(0,2,4,5),p=None,unit=None):
 b=base(mode);a,ah=wrap(b,coarse,p or policy(),unit);z,zh=wrap(b,fine,p or policy(),unit)
 return dict(coarse_request=a,coarse_stdout_sha256=ah,fine_request=z,fine_stdout_sha256=zh)
def good(q):
 r=call(CLI,q);assert(r.returncode,r.stderr)==(0,b''),(r.returncode,r.stderr);assert b'synthetic-demand' not in r.stdout and b'L14_' not in r.stdout;return json.loads(r.stdout)
def dense(q):
 r=q['transport_request']['ledger_request'];h=r['qualified_request']['masked_runs_request']['alignment_request'];g=h['grid']['request'];e=h['envelope']['request']
 start=datetime.datetime.fromisoformat(g['start'].replace('Z','+00:00'))
 hits=Counter(int((datetime.datetime.fromisoformat(t.replace('Z','+00:00'))-start).total_seconds()) for t in g['observations'])
 out=[]
 for w in r['windows']:
  a=Counter()
  for t in range(w['start'],w['end']):
   unique=hits[t//g['step_seconds']*g['step_seconds']]==1
   known=any(x['start']<=t<x['end'] for x in e['schedule'])
   k='qualified' if unique and known else 'unique_unknown' if unique else 'nonunique_known' if known else 'nonunique_unknown'
   a[k,'d']+=1;a[k,'m']+=sum(x['weight'] for x in e['intervals'] if x['start']<=t<x['end'])
  out.append(a)
 return out
def validate(q,a):
 for side in ('coarse','fine'):
  x=q[side+'_request'];actual_j,digest=actual(J,x);assert digest==q[side+'_stdout_sha256']
  for row,truth in zip(a[side+'_bands'],dense(x)):
   for k,v in row['coverage_reasons'].items():assert (v['duration_seconds'],int(v['declared_demand_unit_time']))==(truth[k,'d'],truth[k,'m'])
   td=sum(v for (k,z),v in truth.items() if z=='d');tm=sum(v for (k,z),v in truth.items() if z=='m')
   assert row['qualified_duration_fraction']==(str(Fraction(truth['qualified','d'],td)) if td else None)
   assert row['qualified_demand_fraction']==(str(Fraction(truth['qualified','m'],tm)) if tm else None)
  assert a[side+'_contract_status']==actual_j['contract_status']
  assert a[side+'_bands']==actual_j['bands'][:-1]
class Tests(unittest.TestCase):
 def test_pooled_pass_local_fail(self):
  q=pair();a=good(q);validate(q,a);self.assertEqual((a['coarse_contract_status'],a['fine_contract_status']),('pass','fail'));self.assertEqual(a['parents'][0]['masked_child_fail_ordinals'],[1])
 def test_zero_mass_withheld(self):
  q=pair('zero',p=policy('0'));a=good(q);validate(q,a);self.assertEqual((a['coarse_contract_status'],a['fine_contract_status']),('pass','withheld'));self.assertEqual(a['parents'][0]['masked_child_withheld_ordinals'],[1,2])
 def test_absolute_cap_reverse(self):
  q=pair(fine=(0,2,3,4,5),p=policy('0',1,'4'));a=good(q);validate(q,a);self.assertEqual((a['coarse_contract_status'],a['fine_contract_status']),('fail','pass'));self.assertTrue(a['parents'][0]['pooled_fail_all_children_pass'])
 def test_multi_parent(self):
  q=pair(coarse=(0,2,5),fine=(0,1,2,4,5));a=good(q);validate(q,a);self.assertEqual([v['fine_ordinals'] for v in a['parents']],[[0,1],[2,3]])
 def test_unit_mismatch(self):
  q=pair(unit=dict(duration='seconds',demand='different'));a=good(q);validate(q,a);self.assertEqual((a['coarse_contract_status'],a['fine_contract_status']),('unit_mismatch','unit_mismatch'));self.assertIsNone(a['parents'][0]['clause_transitions'])
 def test_wide_exact(self):
  n=64*31622400;q=pair('wide',coarse=(0,n),fine=(0,31622400,n),p=policy('0'));a=good(q);self.assertEqual(int(a['global']['declared_demand_unit_time']),n*((1<<31)-1))
 def test_refusals(self):
  q=pair()
  for f in (lambda x:x.update(fine_stdout_sha256='0'*64),lambda x:x['fine_request'].update(required_band_ordinals=[0]),lambda x:x['fine_request']['transport_request']['ledger_request']['windows'][1].update(start=3),lambda x:x['fine_request']['transport_request']['ledger_request']['windows'][1].update(start=1),lambda x:x['fine_request']['policy'].update(minimum_qualified_duration_fraction='0'),lambda x:x['fine_request']['transport_request']['ledger_request']['qualified_request'].update(extra=0),lambda x:x['coarse_request']['transport_request']['ledger_request']['windows'][0].update(end=0)):
   z=copy.deepcopy(q);f(z);r=call(CLI,z);self.assertEqual((r.returncode,r.stdout),(2,b''))
  crossing=pair(coarse=(0,3,5),fine=(0,2,4,5));r=call(CLI,crossing);self.assertEqual((r.returncode,r.stdout),(2,b''))
  same=pair(coarse=(0,2,5),fine=(0,2,5));r=call(CLI,same);self.assertEqual((r.returncode,r.stdout),(2,b''))
  for b in (b'{"x":0,"x":1}',b'\xff',b'{"x":1.2}'):r=call(CLI,b);self.assertEqual((r.returncode,r.stdout),(2,b''))
 def test_all_pins(self):
  q=pair();rels=[x['path'] for x in json.loads((P/'SOURCE_PINS.json').read_bytes())['dependencies']]
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);c=root/CLI.relative_to(ROOT);c.parent.mkdir(parents=True);shutil.copyfile(CLI,c)
   for rel in rels:
    p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/rel,p)
   self.assertEqual(call(c,q).returncode,0)
   for rel in rels:
    p=root/rel;old=p.read_bytes();p.write_bytes(b'# changed source\n'+old);r=call(c,q);self.assertEqual((r.returncode,r.stdout),(2,b''));p.unlink();r=call(c,q);self.assertEqual((r.returncode,r.stdout),(2,b''));p.write_bytes(old)
if __name__=='__main__':unittest.main()
