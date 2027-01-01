import unittest
from sequence_sparse import audit
class Test(unittest.TestCase):
 def test_complete(self):
  a=audit({'left_count':2,'right_count':2,'left':{'0':'1','1':'2'},'right':{'0':'3','1':'4'}})
  self.assertEqual([r['full']for r in a['coefficients']],['3','10','8']);self.assertEqual(a['full_sum'],'21')
 def test_sparse(self):
  a=audit({'left_count':3,'right_count':2,'left':{'0':'0','2':'2'},'right':{'0':'3','1':None}})
  self.assertEqual([r['known_pairs']for r in a['coefficients']],[1,0,1,0]);self.assertEqual([r['known_sum']for r in a['coefficients']],['0',None,'6',None]);self.assertEqual([r['full']for r in a['coefficients']],['0',None,None,None]);self.assertIsNone(a['full_sum'])
 def test_states(self):
  a=audit({'left_count':5,'right_count':1,'left':{'0':None,'1':'','2':True,'3':'0'},'right':{'0':'1'}});self.assertEqual([r['state']for r in a['left']],['null','blank','invalid','observed','absent']);self.assertIsNone(a['coefficients'][0]['known_sum']);self.assertEqual(a['coefficients'][3]['full'],'0')
 def test_max(self):
  a=audit({'left_count':32,'right_count':32,'left':{str(i):'1'for i in range(32)},'right':{str(i):'1'for i in range(32)}});self.assertEqual(a['known_pairs'],1024);self.assertEqual(a['declared_pairs'],1024);self.assertEqual(a['full_sum'],'1024');self.assertEqual(len(a['coefficients']),63)
 def test_refuse(self):
  for a in [{'left_count':True,'right_count':1,'left':{},'right':{}},{'left_count':1,'right_count':1,'left':{'00':'1'},'right':{}},{'left_count':1,'right_count':1,'left':{'1':'1'},'right':{}},{'left_count':33,'right_count':1,'left':{},'right':{}}]:
   with self.assertRaises(ValueError):audit(a)
