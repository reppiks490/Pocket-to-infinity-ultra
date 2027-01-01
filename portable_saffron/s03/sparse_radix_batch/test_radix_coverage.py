import unittest
from radix_sparse import audit
def data(rows):return dict(rows=rows,base=10,max_digits=6,places=2,mode='half_even')
class Test(unittest.TestCase):
 def test_composition(self):
  a=audit(data([{'id':'a','value':'1/6'},{'id':'b','value':'-0'}]));self.assertEqual(a['coverage'],'1');self.assertEqual(a['rows'][0]['expansion']['text'],'0.1(6)');self.assertEqual(a['rows'][0]['rounding']['text'],'0.17');self.assertEqual(a['rows'][1]['rounding']['raw'],'-0')
 def test_sparse(self):
  a=audit(data([{'id':'a'},{'id':'b','value':None},{'id':'c','value':' '},{'id':'d','value':False},{'id':'e','value':'0'}]));self.assertEqual([r['state']for r in a['rows']],['absent','null','blank','invalid','observed']);self.assertEqual(a['coverage'],'1/5');self.assertEqual(a['rows'][4]['rounding']['rounded'],'0');self.assertIsNone(a['rows'][0]['expansion'])
 def test_no_observations(self):
  a=audit(data([{'id':'a'},{'id':'b','value':'NaN'}]));self.assertEqual(a['coverage'],'0');self.assertEqual(a['status'],'unknown_incomplete');self.assertEqual(a['expansion_counts'],dict(terminating=0,repeating=0,truncated=0))
 def test_boundary(self):
  a=audit(dict(data([{'id':str(i),'value':'1/7'}for i in range(64)]),max_digits=5));self.assertEqual(a['observed'],64);self.assertEqual(a['expansion_counts']['truncated'],64)
 def test_refuse(self):
  for d in [data([]),data([{'id':'x'}]*2),data([{'id':'x','extra':1}]),dict(data([{'id':'x'}]),base=1),dict(data([{'id':'x'}]),places=True),dict(data([{'id':'x'}]),max_digits=129),dict(data([{'id':'x'}]),mode='invalid')]:
   with self.assertRaises(ValueError):audit(d)
