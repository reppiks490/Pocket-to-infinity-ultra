import unittest,json
from pathlib import Path
from weighted_csv import export,read_rows,FIELDS
def box():return dict(value_low='0',value_high='1',weight_low='0',weight_high='1')
def obj(ids,rs):return dict(declared_ids=ids,records=[dict(id=i,value=v) for i,v in rs],places=2,mode='half_even')
class Tests(unittest.TestCase):
 def test_sample(self):
  x=json.loads(Path('example.json').read_text());rows=read_rows(export(x))
  self.assertEqual(len(rows),22);self.assertEqual(len(FIELDS),18)
  self.assertEqual([r['state'] for r in rows if r['kind']=='record'],['absent','null','blank','invalid','observed','observed'])
  self.assertEqual(next(r for r in rows if r['id']=='complete_status')['detail'],'unknown')
  self.assertEqual(next(r for r in rows if r['id']=='observed_range')['maximum'],'4')
  self.assertFalse(next(r for r in rows if r['id']=='complete_range')['available'])
 def test_text(self):
  raw='β,"\r\n😀';rows=read_rows(export(obj(['a','b','c'],[('a',raw),('b',None),('c','   ')])))
  self.assertEqual(rows[-3]['raw'],raw);self.assertEqual(rows[-2]['state'],'null');self.assertEqual(rows[-1]['state'],'blank')
 def test_maximum(self):
  ids=[str(i) for i in range(64)];rows=read_rows(export(obj(ids,[(i,box()) for i in ids])))
  self.assertEqual(len(rows),80);r=next(r for r in rows if r['id']=='complete_range')
  self.assertTrue(r['available'] and r['zero_total_possible']);self.assertEqual((r['minimum'],r['maximum']),('0','1'))
 def test_refusals(self):
  text=export(obj(['a'],[]))
  for v in [text.replace('kind,','bad,',1),text.replace('null','NaN',1),text+'bad\r\n',text.split('\r\n')[0]+'\r\n']:
   with self.subTest(v=v[:50]),self.assertRaises(ValueError):read_rows(v)
  with self.assertRaises(ValueError):export(obj(['a'],[('a','x'*4096)]))
if __name__=='__main__':unittest.main()
