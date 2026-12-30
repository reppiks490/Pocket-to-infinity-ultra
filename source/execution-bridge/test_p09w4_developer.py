import unittest
from pocket_executor import Executor
P='dev.pep440_select';D='dev.dependency_impact';V='dev.patch_verify'
MATRIX=[
(P,{'versions':['1.0.dev1','1.0rc1','1.0','1.0.post1','1.1','2.0'],'constraints':['>=1.0','<2.0'],'include_prerelease':False},{'selected':'1.1','matching':['1.1','1.0.post1','1.0']}),
(P,{'versions':['1.0+local','1.0','1.0.0','1.0.dev1'],'constraints':['=1.0'],'include_prerelease':True},{'selected':'1.0','matching':['1.0','1.0.0']}),
(P,{'versions':['1.0rc1','1.0.dev9'],'constraints':['<1.0'],'include_prerelease':False},{'selected':None,'matching':[]}),
(P,{'versions':['1.0rc1','1.0.dev9'],'constraints':['<1.0'],'include_prerelease':True},{'selected':'1.0rc1','matching':['1.0rc1','1.0.dev9']}),
(D,{'packages':['app','core','util','test','isolated'],'dependencies':[['app','core','runtime'],['core','util','runtime'],['util','core','runtime'],['test','util','dev']],'changed':['util'],'scopes':['runtime']},{'affected':[{'package':'app','distance':2,'via':'core','root':'util'},{'package':'core','distance':1,'via':'util','root':'util'},{'package':'util','distance':0,'via':None,'root':'util'}],'unaffected':['isolated','test']}),
(D,{'packages':['app','a','b'],'dependencies':[['app','b','runtime'],['app','a','runtime']],'changed':['b','a'],'scopes':['runtime']},{'affected':[{'package':'a','distance':0,'via':None,'root':'a'},{'package':'app','distance':1,'via':'a','root':'a'},{'package':'b','distance':0,'via':None,'root':'b'}],'unaffected':[]}),
(V,{'source':['a','old','c'],'hunks':[{'start':1,'remove':['old'],'insert':['new']}],'expected':['a','new','c']},{'matches':True,'first_mismatch':None,'actual_lines':3,'expected_lines':3,'removed':1,'inserted':1}),
(V,{'source':['a','old'],'hunks':[{'start':1,'remove':['old'],'insert':['new','x']}],'expected':['a','new']},{'matches':False,'first_mismatch':2,'actual_lines':3,'expected_lines':2,'removed':1,'inserted':2})]
NEG=[(P,{'versions':['1.0'],'constraints':['~=1.0'],'include_prerelease':False}),(P,{'versions':['1.0','1.0'],'constraints':[],'include_prerelease':True}),(D,{'packages':['a'],'dependencies':[['a','b','runtime']],'changed':['a'],'scopes':['runtime']}),(D,{'packages':['a'],'dependencies':[],'changed':['b'],'scopes':['runtime']}),(D,{'packages':['a'],'dependencies':[],'changed':['a'],'scopes':['fake']}),(V,{'source':['a'],'hunks':[{'start':0,'remove':['b'],'insert':['c']}],'expected':['c']})]
class DevW4(unittest.TestCase):
 def setUp(self):self.e=Executor(lambda *a:self.fail('network attempted'))
 def test_matrix(self):
  for route,a,x in MATRIX:
   with self.subTest(route=route):
    self.assertEqual(self.e.run(route,a,'plan')['status'],'READY_TO_TEST');r=self.e.run(route,a,'execute');self.assertEqual(r['status'],'EXECUTED');self.assertEqual(r['result'],x)
  for route,a in NEG:
   r=self.e.run(route,a,'execute');self.assertEqual(r['status'],'REFUSED');self.assertFalse(r['attempted'])
 def test_packaging_version_independent_reference(self):
  try:from packaging.version import Version
  except ImportError:self.skipTest('optional independent packaging reference unavailable')
  import operator
  candidates=['0.9','1.0.dev1','1.0a1','1.0b2','1.0rc1','1.0','1.0.0','1.0+rc1','1.0+2','1.0.post1.dev1','1.0.post1','2.0','1!0.1']
  ops={'>':operator.gt,'>=':operator.ge,'=':operator.eq,'<':operator.lt,'<=':operator.le}
  for prerelease in [True,False]:
   for comparators in [[('>=','1.0'),('<','2.0')],[('=','1.0')],[('<','1.0')],[('>','1.0.post1')]]:
    match=[x for x in candidates if (prerelease or not Version(x).is_prerelease) and all(ops[op](Version(x),Version(t)) for op,t in comparators)];match.sort();match.sort(key=Version,reverse=True)
    got=self.e.run(P,{'versions':candidates,'constraints':[op+t for op,t in comparators],'include_prerelease':prerelease},'execute');self.assertEqual(got['result'],{'selected':match[0] if match else None,'matching':match})
 def test_dependency_distances_independent_relaxation(self):
  import random
  for seed in range(8):
   rng=random.Random(seed);pk=[f'p{i}' for i in range(12)];edges=[[a,b,'runtime' if rng.randrange(2) else 'dev']for a in pk for b in pk if a!=b and rng.random()<.2];changed=['p0','p7'];dist={x:0 for x in changed}
   for _ in pk:
    for a,b,scope in edges:
     if scope=='runtime' and b in dist and (a not in dist or dist[a]>dist[b]+1):dist[a]=dist[b]+1
   out=self.e.run(D,{'packages':pk,'dependencies':edges,'changed':changed,'scopes':['runtime']},'execute')['result'];self.assertEqual({x['package']:x['distance'] for x in out['affected']},dist);self.assertEqual(out['unaffected'],sorted(set(pk)-dist.keys()));by={x['package']:x for x in out['affected']}
   for row in by.values():
    if row['distance']==0:self.assertIn(row['root'],changed);self.assertIsNone(row['via'])
    else:self.assertIn([row['package'],row['via'],'runtime'],edges);self.assertEqual(by[row['via']]['distance'],row['distance']-1);self.assertEqual(by[row['via']]['root'],row['root'])
 def test_patch_expected_output_diff_independent(self):
  import difflib
  source=['alpha','old','omega'];expected=['alpha','new','extra','omega'];diff=list(difflib.unified_diff(source,expected,lineterm=''))[2:];parsed=self.e.run('dev.unified_hunk_parse',{'lines':diff},'execute')['result']['hunks'];out=self.e.run(V,{'source':source,'hunks':parsed,'expected':expected},'execute')['result'];self.assertTrue(out['matches']);self.assertNotIn('lines',out);tampered=expected[:];tampered[2]='changed';out=self.e.run(V,{'source':source,'hunks':parsed,'expected':tampered},'execute')['result'];self.assertFalse(out['matches']);self.assertEqual(out['first_mismatch'],2)
if __name__=='__main__':unittest.main()
