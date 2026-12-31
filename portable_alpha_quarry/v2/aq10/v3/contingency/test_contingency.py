import base64,copy,itertools,json,random,subprocess,sys,unittest,hashlib,tempfile,shutil
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=json.loads((HERE/'example.json').read_text())
def run(q,raw=None):
 p=subprocess.run([sys.executable,'-B',str(HERE/'contingency.py')],input=raw if raw is not None else json.dumps(q).encode(),capture_output=True,timeout=60)
 return p.returncode,json.loads(p.stdout)
def independent(q):
 a=q['baseline']['assumptions']; profiles=q['baseline']['profiles']
 grid=list(itertools.product(a['quantities'],a['unit_cost_cents'],a['batches']))
 def calc(ps):
  result={}; common=set(range(1,len(grid)+1))
  for p in ps:
   c,u=p['constraints'],p['uncertainty']; ok=[]; allreasons={}
   for i,(qty,cost,batch) in enumerate(grid,1):
    count=qty*batch; nominal=a['fixed_cost_cents']+count*cost; worst=nominal+count*u['reserve_per_unit_cents']+u['fixed_reserve_cents']
    reasons=[]
    if count<c['min_units']:reasons.append('below_min_units')
    if count>c['max_units']:reasons.append('above_max_units')
    if worst>c['max_worst_cost_cents']:reasons.append('above_worst_cost_limit')
    allreasons[i]=(worst,reasons)
    if not reasons:ok.append(i)
   common &= set(ok);result[p['id']]=allreasons
  return sorted(common),result
 result={}
 for alt in q['alternatives']:
  ps=copy.deepcopy(profiles);d={p['id']:p for p in ps}
  for c in alt['changes']:
   p=d[c['profile_id']];f=c['field'];bucket='constraints' if f in p['constraints'] else 'uncertainty'
   p[bucket][f]=c['value']
  result[alt['id']]=(len(alt['changes']),*calc(ps))
 feasible=[(n,k) for k,(n,ids,_) in result.items() if ids]
 minimum=min((n for n,k in feasible),default=None)
 return result,minimum,sorted(k for n,k in feasible if n==minimum)
class Test(unittest.TestCase):
 def verify(self,q):
  rc,out=run(q);self.assertEqual(rc,0,out)
  expected,n,ties=independent(q)
  self.assertEqual(out['baseline']['comparison']['common_feasible_ids'],[])
  self.assertEqual(out['minimum_changed_fields'],n)
  self.assertEqual(out['minimum_change_alternative_ids'],ties)
  self.assertIsNone(out['selected_alternative_id'])
  wb=base64.b64decode(out['baseline']['nominal_workbook_base64'])
  self.assertEqual(hashlib.sha256(wb).hexdigest(),out['baseline']['nominal_workbook_sha256'])
  for r in out['alternatives']:
   count,ids,pro=expected[r['id']]
   self.assertEqual((r['changed_field_count'],r['common_feasible_ids']),(count,ids))
   self.assertEqual(r['nominal_workbook_sha256'],out['baseline']['nominal_workbook_sha256'])
   self.assertEqual(r['status'],'restores_common_feasibility' if ids else 'still_no_common_feasible')
   self.assertEqual({p['id']:{s['scenario']:(s['worst_case_cost_cents'],s['reasons']) for s in p['scenario_results']} for p in r['profiles']},pro)
  return out
 def test_example(self):
  o=self.verify(BASE);self.assertEqual(o['minimum_changed_fields'],1)
  self.assertEqual(o['minimum_change_alternative_ids'],['increase-low','increase-low-wide'])
  self.assertEqual([r['id'] for r in o['alternatives'] if not r['common_feasible_ids']],['insufficient'])
 def test_none_feasible(self):
  q=copy.deepcopy(BASE);q['alternatives']=[q['alternatives'][2]];self.assertIsNone(self.verify(q)['minimum_changed_fields'])
 def test_seeded_exact_oracles(self):
  rng=random.Random(710)
  for _ in range(12):
   q=copy.deepcopy(BASE)
   q['baseline']['assumptions']['unit_cost_cents']=rng.sample(range(0,15),2)
   q['baseline']['profiles'][1]['uncertainty']['reserve_per_unit_cents']=rng.randrange(6)
   q['baseline']['profiles'][1]['constraints']['max_worst_cost_cents']=rng.randrange(15,100)
   q['alternatives'][3]['changes'][1]['value']=110
   self.verify(q)
 def test_order(self):
  q=copy.deepcopy(BASE);q['baseline']['profiles'].reverse();q['alternatives'].reverse()
  for x in q['alternatives']:x['changes'].reverse()
  a=self.verify(BASE);b=self.verify(q);self.assertEqual(a,b)
 def test_boundary_packages(self):
  q=copy.deepcopy(BASE);q['alternatives']=[{'id':f'p{i}','changes':[{'profile_id':'low','field':'max_units','value':i+3}]} for i in range(8)]
  self.verify(q);q['alternatives'].append({'id':'ninth','changes':q['alternatives'][0]['changes']});self.assertEqual(run(q)[0],2)
 def test_tampered_pin(self):
  with tempfile.TemporaryDirectory() as tmp:
   dest=Path(tmp);shutil.copy(HERE/'contingency.py',dest/'contingency.py')
   (dest/'pinned_profile_comparison.py').write_bytes((HERE/'pinned_profile_comparison.py').read_bytes()+b'\n')
   p=subprocess.run([sys.executable,'-B',str(dest/'contingency.py')],input=json.dumps(BASE).encode(),capture_output=True)
   self.assertEqual((p.returncode,json.loads(p.stdout)),(2,{'error':'pinned_source_mismatch'}))
 def test_refusals(self):
  for mutate in [
   lambda q:q['baseline']['profiles'][0]['constraints'].__setitem__('max_units',12),
   lambda q:q['alternatives'][0]['changes'][0].__setitem__('value',1),
   lambda q:q['alternatives'][0]['changes'][0].__setitem__('value',2),
   lambda q:q['alternatives'][0]['changes'][0].__setitem__('value',True),
   lambda q:q['alternatives'][0]['changes'][0].__setitem__('profile_id','unknown'),
   lambda q:q['alternatives'][0]['changes'][0].__setitem__('field','anything'),
   lambda q:q['alternatives'][0]['changes'].append(q['alternatives'][0]['changes'][0]),
   lambda q:q['alternatives'][0].__setitem__('id',q['alternatives'][1]['id']),
   lambda q:q['alternatives'][0].__setitem__('changes',[]),
   lambda q:q['alternatives'][0]['changes'][0].__setitem__('value',10**8+1),
   lambda q:q['alternatives'][0]['changes'][0].__setitem__('field','min_units'),
   lambda q:q['alternatives'][0]['changes'][0].__setitem__('field','reserve_per_unit_cents')]:
   q=copy.deepcopy(BASE);mutate(q);self.assertEqual(run(q)[0],2)
  self.assertEqual(run(None,b'{"baseline":{},"baseline":{},"alternatives":[]}')[0],2)
if __name__=='__main__':unittest.main()
