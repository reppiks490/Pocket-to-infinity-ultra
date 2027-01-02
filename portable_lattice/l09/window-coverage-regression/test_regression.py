from pathlib import Path
from collections import Counter
import copy,base64,datetime,hashlib,itertools,json,shutil,subprocess,sys,tempfile,unittest
P=Path(__file__).resolve().parent;ROOT=P.parents[2];CLI=P/'coverage_regression.py'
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
J=ROOT/'portable_lattice/l09/window-ledger-quality-contract/quality_contract.py'
def bind(a,b):return dict(before_request=a,before_stdout_sha256=receipt(J,a),after_request=b,after_stdout_sha256=receipt(J,b))
def example(reverse=False):
 a=wrap(load('synthetic-template'));b=wrap(rebound())
 return bind(b,a) if reverse else bind(a,b)
def zero_same():
 d=rebound('zero');d['ledger_request']['windows']=[dict(start=0,end=3)];d['ledger_stdout_sha256']=receipt(C,d['ledger_request']);return wrap(d)
def tickmap(q):
 r=q['transport_request']['ledger_request'];b=r['qualified_request'];h=b['masked_runs_request']['alignment_request'];grid=h['grid']['request'];env=h['envelope']['request'];n=env['window'][1];step=grid['step_seconds']
 hits=Counter(sec(t,grid['start']) for t in grid['observations']);out={}
 for x in range(n):
  z=hits[(x//step)*step];known=any(s['start']<=x<s['end'] for s in env['schedule']);reason='qualified' if z==1 and known else 'unique_unknown' if z==1 else 'nonunique_known' if known else 'nonunique_unknown'
  load=sum(k['weight'] for k in env['intervals'] if k['start']<=x<k['end']);band=next((i for i,w in enumerate(r['windows']) if w['start']<=x<w['end']),-1)
  out[x]=(band,reason,load)
 return out
def good(q,dense_oracle=True):
 z=call(CLI,q);assert (z.returncode,z.stderr)==(0,b''),(z.returncode,z.stderr);a=json.loads(z.stdout)
 assert b'L14_' not in z.stdout and b'synthetic-demand' not in z.stdout
 if dense_oracle:
  l=tickmap(q['before_request']);r=tickmap(q['after_request']);g=Counter();p=Counter();v=Counter()
  for t,(band,c,mass) in l.items():
   br,d,other=r[t];assert band==br;g[(band,c,d)]+=1;p[(band,c,d)]+=mass;v[(band,c,d)]+=other
  for b in a['bands']+[a['global']]:
   for z in b['reason_transitions']:
    c,d=z['before_reason'],z['after_reason'];k=b.get('band_ordinal')
    if k is None:
     vals=[sum(w for (i,x,y),w in h.items() if x==c and y==d) for h in (g,p,v)]
    else:vals=[h[k,c,d] for h in (g,p,v)]
    assert [z['duration_seconds'],int(z['before_declared_demand_unit_time']),int(z['after_declared_demand_unit_time'])]==vals
    assert int(z['declared_demand_delta'])==vals[2]-vals[1]
   assert len(b['reason_transitions'])==16
 return a
class Tests(unittest.TestCase):
 def test_recovery_reversed(self):
  a=good(example());b=good(example(True));self.assertEqual(a['contract_transition'],'definite_recovery');self.assertEqual(b['contract_transition'],'definite_regression')
  tr={(x['before_reason'],x['after_reason']):x for x in a['bands'][0]['reason_transitions']};self.assertEqual(tr['unique_unknown','qualified']['duration_seconds'],1)
  self.assertEqual(a['bands'][0]['clause_transitions']['minimum_qualified_duration_fraction'],'definite_recovery')
 def test_withheld_not_regression(self):
  a=good(bind(wrap(rebound()),zero_same()));self.assertEqual(a['contract_transition'],'qualification_lost');self.assertEqual(a['bands'][0]['clause_transitions']['minimum_qualified_demand_fraction'],'qualification_lost')
  b=good(bind(zero_same(),wrap(load('synthetic-template'))));self.assertEqual(b['contract_transition'],'newly_definite_fail')
 def test_unit_mismatch_and_scope(self):
  a=wrap(rebound(),unit=dict(duration='seconds',demand='other'));b=wrap(load('synthetic-template'),unit=dict(duration='seconds',demand='other'));r=good(bind(a,b));self.assertEqual(r['contract_transition'],'unit_mismatch')
  self.assertEqual(r['bands'][0]['clause_transitions']['minimum_qualified_demand_fraction'],'unit_mismatch')
 def test_large_exact(self):
  x=wrap(load('synthetic-large-template'),policy('0','0'),[0,-1]);r=good(bind(x,x),False);mass=sum(int(z['before_declared_demand_unit_time']) for z in r['global']['reason_transitions']);self.assertEqual(mass,64*31622400*((1<<31)-1));self.assertTrue(all(z['declared_demand_delta']=='0' for z in r['global']['reason_transitions']))
 def test_refusals(self):
  q=example()
  for f in (lambda x:x.update(before_stdout_sha256='0'*64),lambda x:x['after_request']['policy'].update(minimum_qualified_duration_fraction='1'),lambda x:x['after_request'].update(required_band_ordinals=[-1]),lambda x:x['after_request']['expected_units'].update(demand='mismatch'),lambda x:x['after_request']['transport_request']['ledger_request']['windows'][0].update(end=2)):
   y=copy.deepcopy(q);f(y);r=call(CLI,y);self.assertEqual((r.returncode,r.stdout),(2,b''))
  for raw in (b'{"x":1,"x":2}',b'\xff',b'{"x":1.0}'):
   r=call(CLI,raw);self.assertEqual((r.returncode,r.stdout),(2,b''))
 def test_independent_label_change(self):
  a=wrap(load('synthetic-label-before'),policy('1','1'),[-1]);b=wrap(load('synthetic-label-after'),policy('1','1'),[-1]);r=good(bind(a,b))
  self.assertEqual(r['contract_transition'],'definite_recovery')
  t={(x['before_reason'],x['after_reason']):x for x in r['bands'][0]['reason_transitions']}
  self.assertEqual(t['unique_unknown','nonunique_known']['duration_seconds'],2)
  t={(x['before_reason'],x['after_reason']):x for x in r['bands'][-1]['reason_transitions']}
  self.assertEqual(t['nonunique_known','qualified']['duration_seconds'],2)
 def test_all_literal_sources(self):
  q=example();relatives=['portable_lattice/l09/window-ledger-quality-contract/quality_contract.py','portable_lattice/l09/window-ledger-transport/transport.py','portable_lattice/l03/grid_coverage.py','portable_lattice/l03/range-point-reconciliation/reconcile.py','portable_lattice/l03/uncertain-grid/uncertain_grid.py','portable_lattice/l03/verified-grid-entry/verified_entry.py','portable_lattice/l09/capacity-envelope/envelope.py','portable_lattice/l09/grid-envelope-alignment/grid_envelope_alignment.py','portable_lattice/l09/interval_ledger.py','portable_lattice/l09/masked-envelope-runs/masked_runs.py','portable_lattice/l09/range-qualified-mask-runs/qualified_runs.py','portable_lattice/l09/window-qualified-mask-ledger/window_ledger.py','portable_lattice/l14/inert_table.py']
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);cli=root/CLI.relative_to(ROOT);cli.parent.mkdir(parents=True);shutil.copyfile(CLI,cli)
   for rel in relatives:
    p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/rel,p)
   (root/'unrelated.py').write_text('# inert unrelated source\n');a=call(cli,q);self.assertEqual((a.returncode,a.stdout),(0,call(CLI,q).stdout))
   for rel in relatives:
    p=root/rel;b=p.read_bytes();p.write_bytes(bytes([b[0]^1])+b[1:]);r=call(cli,q);self.assertEqual((r.returncode,r.stdout),(2,b''));p.write_bytes(b)
    p.unlink();r=call(cli,q);self.assertEqual((r.returncode,r.stdout),(2,b''));p.write_bytes(b)
if __name__=='__main__':unittest.main()
