import unittest,csv,io,json
from fractions import Fraction as F
from sequence_csv import export,FIELDS
class Test(unittest.TestCase):
 def rows(self,a):
  r=csv.DictReader(io.StringIO(export(a),newline=''));self.assertEqual(r.fieldnames,FIELDS);return list(r)
 def test_sample(self):
  a={'left_count':3,'right_count':2,'left':{'0':'0','2':'2'},'right':{'0':'3','1':None}};r=self.rows(a);self.assertEqual(r[0]['known_pairs'],'2');self.assertEqual(r[0]['declared_pairs'],'6');self.assertEqual(r[0]['full'],'');c=[x for x in r if x['kind']=='coefficient'];self.assertEqual([x['known_sum']for x in c],['0','','6','']);self.assertEqual([x['full']for x in c],['0','','',''])
 def test_max(self):
  r=self.rows(dict(left_count=32,right_count=32,left={str(i):'1'for i in range(32)},right={str(i):'-1'for i in range(32)}));self.assertEqual(len(r),128);self.assertEqual(r[0]['full'],'-1024');self.assertEqual(sum(int(x['declared_pairs'])for x in r if x['kind']=='coefficient'),1024)
 def test_raw(self):
  r=self.rows(dict(left_count=4,right_count=1,left={'0':'💡,\r\n"','1':None,'2':True},right={'0':'-1'}));a=[x for x in r if x['side']=='left'];self.assertEqual([x['state']for x in a],['invalid','null','invalid','absent']);self.assertEqual([x['raw']for x in a],['json:'+json.dumps('💡,\r\n"',ensure_ascii=False),'json:null','json:true',''])
 def test_refuse(self):
  with self.assertRaises(ValueError):export(dict(left_count=33,right_count=1,left={},right={}))
