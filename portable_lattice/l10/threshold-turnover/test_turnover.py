import copy,hashlib,json,subprocess,sys,unittest,itertools
from fractions import Fraction
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def call(path,q):return subprocess.run([sys.executable,'-I','-B',str(path)],input=canon(q),capture_output=True,cwd=ROOT,timeout=60)
def produce(path,q):
 p=call(ROOT/path,q);assert p.returncode==0,p.stderr;return p.stdout
B='portable_lattice/l10/joint-feasibility/joint_feasibility.py';C='portable_lattice/l10/multi-metric-joint/multi_metric.py'
def pin(q):
 for side in ('old','new'):
  c=q[side+'_request']
  for m in c['metrics']:
   req=dict(coupled_request=c['coupled_request'],metric=m['metric'],constraints=m['constraints'])
   m['receipt_sha256']=sha(produce(B,req))
  q[side+'_stdout_sha256']=sha(produce(C,c))
 return q
def example():return json.loads((HERE/'example.json').read_bytes())
def oracle(q):
 spec=q['old_request']['coupled_request'];rows=[w['records'] for w in spec['waves']]
 unknown=[[r['id'] for r in w if r['eligibility']=='unknown'] for w in rows]
 # Independently Cartesian per-wave sets, filter shared equality.
 states=[list(itertools.chain.from_iterable(itertools.combinations(u,n) for n in range(len(u)+1))) for u in unknown]
 count=Counter()
 for x,y in itertools.product(*states):
  if any((v in x)!=(v in y) for v in spec['shared_unknown_ids']):continue
  rates=[]
  for m in q['old_request']['metrics']:
   pair=[]
   for w,chosen in zip(rows,(x,y)):
    eligible=[r for r in w if (r['eligibility']=='eligible' or r['id'] in chosen) and (not m['metric'].startswith('invited_') or r['invited'])]
    accepted=[r for r in eligible if r['invited'] and (r['response_status']=='complete' or ('nonexcluded' in m['metric'] and r['response_status']=='partial'))]
    pair.append(Fraction(len(accepted),len(eligible)) if eligible else None)
   rates.append(pair)
  flags=[]
  for side in ('old','new'):
   if any(v is None for pair in rates for v in pair):flags.append(None);continue
   yes=True
   for m,(a,b) in zip(q[side+'_request']['metrics'],rates):
    vals={'before_rate':a,'after_rate':b,'change':b-a}
    for c in m['constraints']:
     v,t=vals[c['target']],Fraction(c['value']);yes &= {'==':v==t,'<':v<t,'>':v>t,'<=':v<=t,'>=':v>=t}[c['op']]
   flags.append(yes)
  count[tuple(flags)]+=1
 return count
class Turnover(unittest.TestCase):
 def positive(self,q):
  p=call(HERE/'turnover.py',q);self.assertEqual((p.returncode,p.stderr),(0,b''));r=json.loads(p.stdout)
  want=oracle(q) if sum(len(w['records']) for w in q['old_request']['coupled_request']['waves'])<20 else None
  if want is not None:
   self.assertEqual(r['turnover'],dict(neither=want[False,False],old_only=want[True,False],new_only=want[False,True],both=want[True,True],undefined=want[None,None]))
  return r
 def refused(self,q):
  p=call(HERE/'turnover.py',q);self.assertEqual((p.returncode,p.stdout,p.stderr),(2,b'',b'{"error":"INVALID_THRESHOLD_TURNOVER"}\n'))
 def test_equal_marginals_disjoint(self):
  r=self.positive(example());self.assertEqual(r['turnover'],dict(neither=0,old_only=1,new_only=1,both=0,undefined=0))
 def test_same_threshold(self):
  q=example();q['new_request']=copy.deepcopy(q['old_request']);q['new_stdout_sha256']=q['old_stdout_sha256']
  self.assertEqual(self.positive(q)['turnover'],dict(neither=1,old_only=0,new_only=0,both=1,undefined=0))
 def test_stale_receipt(self):
  for key in ('old_stdout_sha256','new_stdout_sha256'):
   q=example();q[key]='0'*64;self.refused(q)
 def test_different_coupling(self):
  q=example();q['new_request']['coupled_request']['shared_unknown_ids']=[];self.refused(pin(q))
 def test_metric_order(self):
  q=example();q['new_request']['metrics'].reverse();self.refused(pin(q))
 def test_different_model(self):
  q=example();q['new_request']['coupled_request']['waves'][0]['records'][0]['response_status']='none';self.refused(pin(q))
 def test_undefined(self):
  q=example()
  for side in ('old','new'):
   spec=q[side+'_request']['coupled_request']
   spec['roster_ids']=['private-partial']
   for w in spec['waves']:w['records']=[r for r in w['records'] if r['id']=='private-partial']
  r=self.positive(pin(q));self.assertEqual(r['turnover']['undefined'],1)
 def test_no_ids(self):
  p=call(HERE/'turnover.py',example());self.assertEqual(p.returncode,0);self.assertNotIn(b'private-',p.stdout)
 def test_uncoupled_change_constraints(self):
  q=example()
  for side in ('old','new'):
   q[side+'_request']['coupled_request']['shared_unknown_ids']=[]
   q[side+'_request']['metrics'][0]['constraints']=[dict(target='change',op='>' if side=='old' else '<',value='0')]
  self.positive(pin(q))
 def test_max_shared_assignments(self):
  q=example()
  for side in ('old','new'):
   spec=q[side+'_request']['coupled_request']
   ids=['synthetic-'+str(i) for i in range(12)]
   spec['roster_ids']=['private-complete','private-none']+ids;spec['shared_unknown_ids']=ids
   for w in spec['waves']:
    w['records']=[r for r in w['records'] if r['eligibility']=='eligible']+[dict(id=i,eligibility='unknown',invited=True,response_status='partial') for i in ids]
  r=self.positive(pin(q));self.assertEqual(r['assignment_count'],4096)
  self.assertEqual(r['turnover'],dict(neither=4083,old_only=1,new_only=12,both=0,undefined=0))
  for side in ('old','new'):
   spec=q[side+'_request']['coupled_request'];spec['roster_ids'].append('extra');spec['shared_unknown_ids'].append('extra')
   for w in spec['waves']:w['records'].append(dict(id='extra',eligibility='unknown',invited=True,response_status='partial'))
  self.refused(q)
 def test_other_metric_undefined(self):
  q=example()
  for side in ('old','new'):
   req=q[side+'_request'];spec=req['coupled_request']
   req['metrics'][1]['metric']='invited_eligible_complete'
   spec['roster_ids']=['uninvited'];spec['shared_unknown_ids']=[]
   for w in spec['waves']:w['records']=[dict(id='uninvited',eligibility='eligible',invited=False,response_status='none')]
  r=self.positive(pin(q));self.assertEqual(r['turnover'],dict(neither=0,old_only=0,new_only=0,both=0,undefined=1))
 def test_raw_refusals(self):
  for raw in (b'{"old_request":{},"old_request":{}}',b'{"old_request":1}',b'{"old_request":NaN}'):
   p=subprocess.run([sys.executable,'-I','-B',str(HERE/'turnover.py')],input=raw,capture_output=True)
   self.assertEqual((p.returncode,p.stdout,p.stderr),(2,b'',b'{"error":"INVALID_THRESHOLD_TURNOVER"}\n'))
if __name__=='__main__':unittest.main(verbosity=2)
