import unittest
from affine import evaluate,point,matrix,apply,inverse
class Tests(unittest.TestCase):
 def test_transform(self):
  o={'matrix':[['2','1','3'],['0','-1','2']],'points':[['1','2'],['0','0']]}
  r=evaluate(o);self.assertEqual(r['transformed'],[['7','0'],['3','2']]);self.assertEqual(r['determinant'],'-2');self.assertEqual(r['orientation'],'reversed')
  m=matrix(o['matrix']);self.assertEqual(apply(inverse(m),apply(m,point(['1','2']))),point(['1','2']))
 def test_singular(self):
  r=evaluate({'matrix':[['1','2','0'],['2','4','1']],'points':[['1','2']]});self.assertEqual(r['transformed'],[['5','11']]);self.assertIsNone(r['inverse']);self.assertEqual(r['orientation'],'collapsed')
 def test_cancellation(self):
  r=evaluate({'matrix':[['1','-1','0'],['0','1','0']],'points':[['100000000000000000000000001','100000000000000000000000000']]});self.assertEqual(r['transformed'][0][0],'1')
 def test_max(self):
  r=evaluate({'matrix':[['1/3','0','1/7'],['0','2/5','0']],'points':[[str(i),'1'] for i in range(64)]});self.assertEqual(len(r['transformed']),64);self.assertEqual(r['transformed'][0],['1/7','2/5'])
 def test_refusal(self):
  good={'matrix':[['1','0','0'],['0','1','0']],'points':[['0','1']]}
  for v in [{**good,'points':[]},{**good,'points':[['0','1']]*65},{**good,'points':[[True,'1']]},{**good,'matrix':[['1','0'],['0','1']]},{**good,'matrix':[['1/0','0','0'],['0','1','0']]},{**good,'points':[['1e3','0']]}]:
   with self.assertRaises(ValueError):evaluate(v)
if __name__=='__main__':unittest.main()
