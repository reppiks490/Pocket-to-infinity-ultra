import unittest,csv,io,json
from radix_csv import export,FIELDS
def d(rows):return dict(rows=rows,base=10,max_digits=128,places=2,mode='half_even')
class Test(unittest.TestCase):
 def rows(self,a):
  r=csv.DictReader(io.StringIO(export(a),newline=''));self.assertEqual(r.fieldnames,FIELDS);return list(r)
 def test_sample(self):
  r=self.rows(d([{'id':'a','value':'1/6'},{'id':'b'}]));e=next(x for x in r if x['kind']=='expansion');q=next(x for x in r if x['kind']=='rounding');self.assertEqual((e['status'],e['text'],e['repeat'],e['value']),('repeating','0.1(6)','6','4/25'));self.assertEqual((q['text'],q['value'],q['error']),('0.17','17/100','1/300'));self.assertEqual(len([x for x in r if x['id']=='b']),1)
 def test_max(self):
  r=self.rows(d([{'id':str(i),'value':'1/131'}for i in range(64)]));self.assertEqual(len(r),208);e=[x for x in r if x['kind']=='expansion'];self.assertEqual(len(e),64);self.assertTrue(all(x['status']=='truncated' and len(x['digits'])==128 for x in e))
 def test_raw(self):
  r=self.rows(d([{'id':'a','value':'💡,\r\n"'},{'id':'b','value':None},{'id':'c','value':False},{'id':'d','value':'-0'},{'id':'e'}]));a=[x for x in r if x['kind']=='input'];self.assertEqual([x['state']for x in a],['invalid','null','invalid','observed','absent']);self.assertEqual(a[0]['raw'],'json:'+json.dumps('💡,\r\n"',ensure_ascii=False));self.assertEqual(a[3]['raw'],'json:"-0"');self.assertEqual(a[3]['exact'],'0')
 def test_refuse(self):
  with self.assertRaises(ValueError):export(d([{'id':str(i)}for i in range(65)]))
